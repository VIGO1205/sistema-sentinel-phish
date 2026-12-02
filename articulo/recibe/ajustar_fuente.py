from pathlib import Path
P=Path(__file__).resolve().parent/'manuscrito_fuente.txt'
text=P.read_text(encoding='utf-8')
text=text.replace('de 54,38 % al inicio a 38,75 % en la quinta práctica y terminó en 53,13 %','de 54,4 % al inicio a 38,8 % en la quinta práctica y terminó en 53,1 %')
text=text.replace('una regla fija basada en la secuencia previa del sistema','reglas basadas en el error histórico por escenario')
new='La referencia de reglas prioriza el mayor error suavizado, alterna variantes, asigna nivel uno si esa tasa supera 0,50 y nivel dos en otro caso, y presenta un control cada tres rondas. '
if new not in text: text=text.replace('La referencia de cobertura conserva',new+'La referencia de cobertura conserva')
new='Rozema y Davis (2026) aportan una reproducción de campo que considera dificultad mediante la Phish Scale y evalúa resultados organizacionales. Su trabajo refuerza la necesidad de contextualizar las medidas y conservar referencias para atribuir un efecto al entrenamiento. En este estudio se adopta esa preocupación metodológica, aunque el origen sintético impide trasladar sus conclusiones sobre empleados a los perfiles generados.\n\n'
if new not in text: text=text.replace('La inclusión de controles legítimos permite',new+'La inclusión de controles legítimos permite')
P.write_text(text,encoding='utf-8')
