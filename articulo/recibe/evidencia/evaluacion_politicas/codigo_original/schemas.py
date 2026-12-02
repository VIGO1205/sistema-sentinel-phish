from typing import Literal
from pydantic import BaseModel, Field


class DatasetConfig(BaseModel):
    name: str = Field(default='Experimento de comportamiento', min_length=3, max_length=100)
    participants: int = Field(default=160, ge=60, le=1000)
    rounds: int = Field(default=10, ge=8, le=20)
    seed: int = Field(default=2026, ge=0, le=2**31 - 1)
    mechanism: Literal['heterogeneous', 'nonlinear', 'shift'] = 'heterogeneous'
    legitimate_ratio: float = Field(default=0.3, ge=0.15, le=0.6)
    noise: float = Field(default=0.08, ge=0, le=0.3)
    learning_rate: float = Field(default=0.12, ge=0, le=0.35)


class TrainingConfig(BaseModel):
    split: Literal['participants', 'temporal'] = 'participants'
    repetitions: int = Field(default=3, ge=1, le=5)
    search_budget: int = Field(default=12, ge=1, le=60)
    primary_metric: Literal['f1_macro', 'balanced_accuracy', 'brier'] = 'brier'
    bootstrap_samples: int = Field(default=200, ge=100, le=1000)
    timeout_seconds: int = Field(default=300, ge=30, le=1800)
    max_iter: int = Field(default=2000, ge=200, le=20000)
    svm_max_iter: int = Field(default=50000, ge=1000, le=200000)
    learning_curves: bool = True
    robustness: bool = True


class RecommendationIn(BaseModel):
    dataset_id: str
    participant_id: str = Field(min_length=1, max_length=40)
    target_error: float = Field(default=0.35, ge=0.15, le=0.6)


class SimulationConfig(BaseModel):
    participants: int = Field(default=24, ge=12, le=100)
    rounds: int = Field(default=6, ge=3, le=12)
    seed: int = Field(default=8128, ge=0, le=2**31 - 1)
    mechanism: Literal['heterogeneous', 'nonlinear', 'shift'] = 'heterogeneous'
    learning_rate: float = Field(default=0.12, ge=0, le=0.35)
    noise: float = Field(default=0.08, ge=0, le=0.3)
    repetitions: int = Field(default=1, ge=1, le=5)
    all_mechanisms: bool = False
    include_legacy: bool = False
