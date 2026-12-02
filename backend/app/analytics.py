from collections import defaultdict
from datetime import datetime, time
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import object_session
from .models import Campaign, Department, Participant, Result, Template
from .learning import outcome_key
from .scenarios import SCENARIOS, exercise_template


def filtered_data(db, start=None, end=None, department_id=None, campaign_id=None):
    try:
        start_date = datetime.fromisoformat(start).replace(tzinfo=None) if start else None
        end_date = datetime.combine(datetime.fromisoformat(end).date(), time.max) if end else None
        if start_date and end_date and start_date > end_date:
            raise ValueError()
    except ValueError:
        raise HTTPException(422, 'El intervalo de fechas no es válido.')
    campaigns = db.scalars(select(Campaign)).all()
    if campaign_id:
        campaigns = [c for c in campaigns if c.id == campaign_id]
    if start_date:
        campaigns = [c for c in campaigns if c.created_at >= start_date]
    if end_date:
        campaigns = [c for c in campaigns if c.created_at <= end_date]
    ids = [c.id for c in campaigns]
    results = db.scalars(select(Result).where(Result.campaign_id.in_(ids))).all() if ids else []
    if department_id:
        results = [r for r in results if r.participant.department_id == department_id]
        relevant = {r.campaign_id for r in results}
        campaigns = [c for c in campaigns if c.id in relevant or c.department_id == department_id]
    return campaigns, results


def metrics(results):
    delivered = [r for r in results if r.sent_at]
    phishing = [r for r in delivered if exercise_template(r).message_type == 'phishing']
    controls = [r for r in delivered if exercise_template(r).message_type == 'legitimate']
    clicks = sum(bool(r.clicked_at) for r in phishing)
    reports = sum(bool(r.reported_at) for r in phishing)
    count = len(phishing)
    assessments = [outcome_key(r) for r in delivered]
    decisions = sum(item in ('correct', 'missed', 'false_positive') for item in assessments)
    correct = assessments.count('correct')
    return dict(delivered=len(delivered), phishing_delivered=count, control_delivered=len(controls), clicks=clicks, reports=reports,
                click_rate=round(clicks / count * 100, 1) if count else 0, report_rate=round(reports / count * 100, 1) if count else 0,
                submissions=sum(bool(r.submitted_at) for r in phishing), approvals=sum(bool(r.approved_at) for r in delivered), acknowledgements=sum(bool(r.acknowledged_at) for r in delivered), declines=sum(bool(r.declined_at) for r in delivered), correct=correct, missed=assessments.count('missed'),
                false_positives=assessments.count('false_positive'), pending=assessments.count('pending'), legacy=assessments.count('legacy'),
                evaluated_decisions=decisions, accuracy=round(100 * correct / decisions, 1) if decisions else None,
                false_positive_rate=round(100 * sum(r.decision in ('report', 'reject') for r in controls) / len(controls), 1) if controls else None)


def breakdown(results, group):
    groups = defaultdict(list)
    for result in results:
        template = exercise_template(result)
        key = template.scenario if group == 'scenario' else template.difficulty if group == 'level' else template.id
        groups[key].append(result)
    rows = []
    for key, subset in groups.items():
        template = exercise_template(subset[0])
        label = SCENARIOS[key]['label'] if group == 'scenario' else f'Nivel {key}' if group == 'level' else template.name
        rows.append(dict(id=key, label=label, scenario=template.scenario, variant_key=template.variant_key if group == 'variant' else None, difficulty=template.difficulty if group != 'scenario' else None, **metrics(subset)))
    return sorted(rows, key=lambda row: str(row['id']))


def dashboard(db, **filters):
    campaigns, results = filtered_data(db, **filters)
    totals = metrics(results)
    departments = []
    for dep in db.scalars(select(Department).order_by(Department.name)).all():
        if filters.get('department_id') and dep.id != filters['department_id']:
            continue
        subset = [r for r in results if r.participant.department_id == dep.id]
        departments.append(dict(id=dep.id, name=dep.name, **metrics(subset)))
    monthly = defaultdict(list)
    for r in results:
        if r.sent_at:
            monthly[r.sent_at.strftime('%Y-%m')].append(r)
    trend = [dict(month=k, **metrics(v)) for k, v in sorted(monthly.items())]
    histories = defaultdict(list)
    for r in results:
        if r.sent_at:
            histories[r.participant_id].append(r)
    risk = {'high': 0, 'medium': 0, 'low': 0}
    for history in histories.values():
        history.sort(key=lambda r: r.sent_at, reverse=True)
        recent = [r for r in history if exercise_template(r).message_type == 'phishing' and (r.clicked_at or r.reported_at or r.decision)][:3]
        if not recent:
            continue
        level = 'high' if sum(bool(r.clicked_at) for r in recent) >= 2 else 'medium' if any(r.clicked_at for r in recent) else 'low'
        risk[level] += 1
    campaign_rows = [campaign_view(c, [r for r in results if r.campaign_id == c.id]) for c in sorted(campaigns, key=lambda c: c.created_at, reverse=True)]
    return dict(**totals, total_campaigns=len(campaigns), executed_campaigns=sum(c.status in ('active', 'completed') for c in campaigns), active_campaigns=sum(c.status == 'active' for c in campaigns), scheduled_campaigns=sum(c.status == 'scheduled' for c in campaigns), completed_campaigns=sum(c.status == 'completed' for c in campaigns), participants=len(histories), departments=departments, trend=trend, risk=risk, campaigns=campaign_rows, scenario_stats=breakdown(results, 'scenario'), variant_stats=breakdown(results, 'variant'), level_stats=breakdown(results, 'level'), improvement=round(trend[0]['click_rate'] - trend[-1]['click_rate'], 1) if len(trend) > 1 else None)


def campaign_view(c, results):
    pool = object_session(c).scalars(select(Template).where(Template.id.in_(c.template_ids))).all() if c.template_ids else [c.template]
    levels = sorted(set(t.difficulty for t in pool))
    kinds = set(t.message_type for t in pool)
    scenarios = sorted(set(t.scenario for t in pool))
    composition = [dict(id=t.id, name=t.name, difficulty=t.difficulty, message_type=t.message_type, scenario=t.scenario, scenario_label=SCENARIOS[t.scenario]['label'], variant_key=t.variant_key) for t in pool]
    return dict(id=c.id, name=c.name, department_id=c.department_id, template_id=c.template_id, template_ids=[t.id for t in pool], composition=composition, template_name=c.template.name if len(pool) == 1 else f'{len(pool)} variantes seleccionadas', difficulty=levels[0] if len(levels) == 1 else None, difficulty_levels=levels, message_type=next(iter(kinds)) if len(kinds) == 1 else 'mixed', scenario_label=SCENARIOS[scenarios[0]]['label'] if len(scenarios) == 1 else f'{len(scenarios)} escenarios', experience_version=c.template.experience_version, status=c.status, authorized=c.authorized, scheduled_at=c.scheduled_at, created_at=c.created_at, participants=len(results), repeated_experiences=sum(r.repeated_experience for r in results), scenario_stats=breakdown(results, 'scenario'), variant_stats=breakdown(results, 'variant'), level_stats=breakdown(results, 'level'), **metrics(results))
