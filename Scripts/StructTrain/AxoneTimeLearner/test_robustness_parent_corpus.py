"""Corpus fidelity guards; JSON formatting cannot change experimental inputs."""
import copy,hashlib,json,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import robustness_parent_corpus as p

def fixture():
    source=dict(kind='axone_main_input_corpus',schema_version=1,nominal_span_ms=100,frequency_hz=20000,M=4,
        target=dict(isi_s=[.001,.002,.003,.004]),historical_matrix=[dict(isi_s=[.001,.003,.002,.004])],
        independent_foils=[dict(seed=42,isi_s=[.002,.001,.004,.003])],physical_extra=dict(enabled=True))
    raw=(json.dumps(source,indent=2)+'\n').encode();ref=dict(workspace_path=p.BASE+'span100_f20000.json',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    declaration=dict(kind='axone_all_spans_robustness_source_corpus',span_ms=100,frequency_hz=20000,M=4,parent_corpus_record=ref,
        nominal_target_exact=copy.deepcopy(source['target']),historical_matrix_exact=copy.deepcopy(source['historical_matrix']))
    return raw,declaration,source

class ParentCorpus(unittest.TestCase):
    def test_qt_reformatted_native_json_is_the_same_full_corpus(self):
        raw,declaration,source=fixture();native=json.dumps(source,sort_keys=True,separators=(',',':')).encode()
        self.assertNotEqual(hashlib.sha256(raw).hexdigest(),hashlib.sha256(native).hexdigest())
        self.assertEqual(p.validate(raw,declaration,json.loads(native)),source)
    def test_integer_and_decimal_json_numbers_may_denote_the_same_value(self):
        raw,declaration,source=fixture();source['independent_foils'][0]['seed']=42.
        self.assertEqual(p.validate(raw,declaration,source)['independent_foils'][0]['seed'],42)
    def test_native_boolean_cannot_replace_number(self):
        raw,declaration,source=fixture();source['schema_version']=True
        with self.assertRaisesRegex(ValueError,'full_native_corpus_changed'):p.validate(raw,declaration,source)
    def test_changed_foil_is_detected_even_when_target_and_history_are_equal(self):
        raw,declaration,source=fixture();source['independent_foils'][0]['seed']=43
        with self.assertRaisesRegex(ValueError,'full_native_corpus_changed'):p.validate(raw,declaration,source)
    def test_dropped_or_extra_native_fields_are_rejected(self):
        for mode in ('drop','extra'):
            raw,declaration,source=fixture()
            if mode=='drop':source.pop('physical_extra')
            else:source['unexpected']=True
            with self.assertRaises(ValueError):p.validate(raw,declaration,source)
    def test_native_list_order_and_decimal_strings_are_not_normalized(self):
        raw,declaration,source=fixture();source['target']['isi_s'].reverse()
        with self.assertRaises(ValueError):p.validate(raw,declaration,source)
        raw,declaration,source=fixture();source['target']['isi_s'][0]='.001'
        with self.assertRaises(ValueError):p.validate(raw,declaration,source)
    def test_source_fingerprint_still_requires_exact_canonical_bytes(self):
        raw,declaration,source=fixture()
        with self.assertRaisesRegex(ValueError,'published_source_fingerprint'):p.validate(raw+b' ',declaration,source)
        self.assertEqual(p.validate(raw.replace(b'\n',b'\r\n'),declaration,source),source)
    def test_unrelated_source_path_and_boolean_size_are_rejected(self):
        for change in (dict(workspace_path='outside.json'),dict(bytes=True),dict(sha256='bad')):
            raw,declaration,source=fixture();declaration['parent_corpus_record'].update(change)
            with self.assertRaises(ValueError):p.validate(raw,declaration,source)
    def test_all_five_spans_are_explicit_and_boolean_duration_is_rejected(self):
        for span in p.SPANS:
            raw,declaration,source=fixture();declaration['span_ms']=span;declaration['parent_corpus_record']['workspace_path']=p.BASE+f'span{span}_f20000.json'
            self.assertTrue(p.source_member(declaration).endswith(f'span{span}_f20000.json'))
        raw,declaration,source=fixture();declaration['span_ms']=True
        with self.assertRaises(ValueError):p.validate(raw,declaration,source)
    def test_p7_pattern_or_physical_domain_cannot_change(self):
        for change in (dict(frequency_hz=40000),dict(M=3),dict(nominal_target_exact={})):
            raw,declaration,source=fixture();declaration.update(change)
            with self.assertRaises(ValueError):p.validate(raw,declaration,source)
    def test_source_registration_is_required_before_any_file_read(self):
        raw,declaration,source=fixture()
        with self.assertRaisesRegex(ValueError,'registered_P6_source'):p.registered(Path('unused'),{},declaration,source)
    def test_nonfinite_values_cannot_match(self):
        self.assertFalse(p.same_json(float('nan'),float('nan')));self.assertFalse(p.same_json(float('inf'),float('inf')))

if __name__=='__main__':unittest.main()
