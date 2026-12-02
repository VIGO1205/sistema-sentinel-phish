from pathlib import Path
P=Path(__file__).resolve().parent/'manuscrito_fuente.txt'
t=P.read_text(encoding='utf-8')
parts=t.split('\n\n')
index=next(i for i,p in enumerate(parts) if p.startswith('@FIGURE 4'))
figure=parts.pop(index)
figure=figure.replace('no son épocas de aprendizaje.','no son épocas de aprendizaje y R0–R2 identifican las réplicas.')
destination=next(i for i,p in enumerate(parts) if p.startswith('El tiempo medio de búsqueda'))+1
parts.insert(destination,figure)
P.write_text('\n\n'.join(parts),encoding='utf-8')
