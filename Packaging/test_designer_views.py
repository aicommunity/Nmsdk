"""Synthetic Designer snapshot pairs. No trial archive or GUI is required."""
import json
import unittest

from designer_views import compare


def snapshot(ui='<Interfaces/>'):
    config = ('<Project Version="2.1"><General><InterfaceFileName>Interface.xml</InterfaceFileName>'
              '</General><Channels><00><ModelFileName>M.xml</ModelFileName>'
              '<ParametersFileName>P.xml</ParametersFileName></00></Channels></Project>')
    model = ('<Model Class="Model"><Parameters><Coord>0 0 0</Coord></Parameters><Components>'
             '<A Class="Source"><Parameters><Coord Size="3">1 2 3</Coord></Parameters>'
             '<Components><B Class="Inner"><Parameters><Coord>-1 1 0</Coord></Parameters>'
             '</B></Components></A></Components></Model>')
    return {'Project.ini': config.encode(), 'M.xml': f'<Save>{model}</Save>'.encode(),
            'P.xml': f'<SaveProperties>{model}</SaveProperties>'.encode(), 'Interface.xml': ui.encode()}


def qt(modern=False, repeat=False):
    role = ('<SerieYKind>1</SerieYKind><SerieYComponent>A.B</SerieYComponent>'
            '<SerieYProperty>Output</SerieYProperty><SerieYJx>0</SerieYJx>'
            '<SerieYJy>1</SerieYJy><SerieXKind>0</SerieXKind>') if modern else ''
    series = ('<SerieNameComponent>A.B</SerieNameComponent><SerieNameProperty>Output</SerieNameProperty>'
              '<SerieJx>0</SerieJx><SerieJy>1</SerieJy><SerieColor>-456</SerieColor>'+role)
    diagram = 'UModernDiagramContainerWidget' if modern else 'UDrawEngineWidget'
    count = 2 if repeat else 1
    rows = ''.join(f'<serie_{i}>{series}</serie_{i}>' for i in range(count))
    return snapshot(f'<Interfaces><UGEngineControllWidget/><UGEngineControllWidget.{diagram}/>'
                    '<UGEngineControllWidget.UWatch><TabCount>1</TabCount><Tabs><name_1>tab_2</name_1>'
                    '</Tabs></UGEngineControllWidget.UWatch><UGEngineControllWidget.UWatch.tab_2>'
                    '<GridColCount>1</GridColCount><GridRowCount>1</GridRowCount><GraphCount>1</GraphCount>'
                    f'<graph_0><AxisXmax>0.4</AxisXmax><SeriesCount>{count}</SeriesCount>{rows}</graph_0>'
                    '</UGEngineControllWidget.UWatch.tab_2></Interfaces>')


def edited(files, name, old, new):
    assert old in files[name]
    return {**files, name: files[name].replace(old, new)}


class DesignerViews(unittest.TestCase):
    def test_numeric_coordinates_named_nested_nodes(self):
        before = snapshot()
        after = dict(before)
        for name in ('M.xml', 'P.xml'):
            after[name] = after[name].replace(b'-1 1 0', b'-1 2 0').replace(b'1 2 3', b'1.0 2 0')
        result = compare(before, after)
        self.assertEqual((result['nodes'], result['upper']), (2, 1))
        self.assertEqual((result['xyChanged'], result['xyChangedUpper']), (1, 0))
        self.assertEqual((result['zChanged'], result['zChangedUpper']), (1, 1))
        self.assertEqual(result['details']['xyChanged'][0]['path'], 'Model.A.B')
        json.dumps(result, allow_nan=False)

    def test_lost_coord_and_parameter_override(self):
        before = snapshot()
        after = edited(before, 'P.xml', b'-1 1 0', b'0 0 0')
        result = compare(before, after)
        self.assertEqual((result['xyChanged'], result['documentMismatchAfter']), (1, 1))
        after = edited(before, 'M.xml', b'<Coord>-1 1 0</Coord>', b'')
        self.assertEqual(compare(before, after)['missingCoordAfter'], 1)

    def test_replacement_does_not_hide_loss(self):
        before = snapshot()
        after = dict(before)
        for name in ('M.xml', 'P.xml'):
            after[name] = after[name].replace(b'<B ', b'<C ').replace(b'</B>', b'</C>')
        result = compare(before, after)
        self.assertEqual((result['removed'], result['added'], result['addedUpper']), (1, 1, 0))
        self.assertEqual(result['details']['removed'], ['Model.A.B'])

    def test_old_channel_and_blank_interface(self):
        before = snapshot()
        before['Project.ini'] = before['Project.ini'].replace(b' Version="2.1"', b'').replace(
            b'</General><Channels><00>', b'').replace(b'</00></Channels>', b'</General>')
        result = compare(before, snapshot())
        self.assertEqual((result['version'], result['versionAfter'], result['tabs']), ('1.0', '2.1', 0))
        self.assertNotIn('details', result)

    def test_schema_upgrade_ignores_formatting(self):
        after = edited(qt(True), 'Interface.xml', b'0.4', b'0.40000000000000002')
        after['settings.qt'] = b'new'
        result = compare(qt(), after)
        self.assertTrue(result['diagramUpgrade'] and result['settingsAdded'])
        self.assertEqual((result['series'], result['bindingChanges'], result['axisChanges']), (1, 0, 0))
        self.assertNotIn('details', result)

    def test_explicit_roles_override_compatibility_fields(self):
        for old, new in [(b'>A.B</SerieY', b'>X</SerieY'), (b'>1</SerieYJy>', b'>2</SerieYJy>'),
                         (b'</serie_0>', b'<SerieChannel>2</SerieChannel></serie_0>'),
                         (b'>0</SerieXKind>', b'>1</SerieXKind>'),
                         (b'</serie_0>', b'<SerieYSlice>1</SerieYSlice></serie_0>')]:
            with self.subTest(new=new):
                result = compare(qt(), edited(qt(True), 'Interface.xml', old, new))
                self.assertEqual(result['bindingChanges'], 1)

    def test_multiplicity_and_tab_loss(self):
        result = compare(qt(repeat=True), qt())
        self.assertEqual(result['seriesRemoved'], 1)
        result = compare(qt(), snapshot())
        self.assertEqual((result['tabsRemoved'], result['graphsRemoved'], result['seriesRemoved']), (1, 1, 1))
        self.assertEqual(result['controllersLost'], 3)

    def test_limits_and_style_are_independent(self):
        after = edited(qt(), 'Interface.xml', b'0.4', b'5')
        result = compare(qt(), edited(after, 'Interface.xml', b'-456', b'-123'))
        self.assertEqual((result['AxisXmaxChanges'], result['styleChanges'], result['bindingChanges']), (1, 1, 0))

    def test_legacy_form_keeps_numeric_records(self):
        form = ('<Interfaces><UWatchForm><PageCount>1</PageCount><UWatchFrame_1>'
                '<0><Type>256</Type></0><1><Type>512</Type></1></UWatchFrame_1></UWatchForm></Interfaces>')
        before = snapshot(form)
        result = compare(before, snapshot(form.replace('512', '256')))
        self.assertEqual((result['legacyRows'], result['legacyRowsAfter'], result['legacyChanged']), (2, 2, True))
        self.assertTrue(compare(before, snapshot())['legacyLost'])
        self.assertTrue(compare(snapshot('<Interfaces><UWatchForm/></Interfaces>'), snapshot())['legacyLost'])

    def test_reject_ambiguous_names_and_corruption(self):
        before = qt()
        for bad in [{**before, 'project.ini': before['Project.ini']},
                    edited(before, 'Project.ini', b'Interface.xml', b'interface.xml'),
                    edited(before, 'Project.ini', b'M.xml', b'../M.xml'),
                    edited(before, 'M.xml', b'1 2 3', b'1 2'),
                    edited(before, 'P.xml', b'1 2 3', b'1 2 NaN'),
                    edited(before, 'Interface.xml', b'<GraphCount>1', b'<GraphCount>2'),
                    edited(before, 'Interface.xml', b'<SeriesCount>1', b'<SeriesCount>0'),
                    edited(before, 'Interface.xml', b'</Interfaces>', b'')]:
            with self.assertRaises(ValueError):
                compare(before, bad)


if __name__ == '__main__':
    unittest.main()
