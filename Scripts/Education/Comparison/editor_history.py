"""Replay the numerical part of the Qt editor using four XML implementations."""
from xml_history import blob, db, lab, run
from pathlib import Path

if __name__ == '__main__':
    widget = 'GUI/Qt/UComponentsListWidgetModern.cpp'
    historical = blob(db, '4d93d8df09', widget).decode('utf-8')
    start = historical.index('template<class Number>\nQString formatNumericMatrix')
    formatter = historical[start:historical.index('\n}', start)+2]
    selected = (Path('Rdk') / widget).read_text(encoding='utf-8')
    assert 'numericMatrixEditorText(' not in selected
    assert 'cont->GetPropertyValue(i->first, buffer);' in selected
    assert 'raw = precise;' in historical
    code = Path(__file__).with_name('editor_history.inc').read_text(encoding='utf-8')
    code = code.replace('// FORMATTER', formatter)
    run(['selected', 'f0d6078d0a', '4d93d8df09', '29a574885d'],
        code.encode(), 'Editor', lab/'editor-history',
        lambda key, body: (b'#define PRECISE_WIDGET 1\n' if key == '4d93d8df09' else b'') + body)
