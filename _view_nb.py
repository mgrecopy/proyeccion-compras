import json
from pathlib import Path
nb = json.loads(Path('Versiones pagos.ipynb').read_text(encoding='utf-8'))
for i, cell in enumerate(nb.get('cells', [])):
    print(f"Cell {i} ({cell.get('cell_type')}):")
    src = ''.join(cell.get('source', []))
    if len(src) > 500:
        src = src[:500] + '...'
    print(src)
    print('-'*40)
