"""Only the four response representation counterexamples added after412-01."""
import subprocess
import unittest

from full_bound_p7_artifacts import check_compiler_response


class FullP7Response(unittest.TestCase):
    def test_01_terminal_LF_and_CRLF_are_checked_as_response_whitespace(self):
        arguments = ['cl.exe', '/O2', r'/IC:\Program Files\SDK\include']
        text = subprocess.list2cmdline(arguments[1:])+'\n'
        for value in (text, text.replace('\n', '\r\n')):
            self.assertEqual(check_compiler_response(arguments, value)['argument_count'], 2)

    def test_02_corpus_quotes_and_spaces_preserve_the_exact_producer_representation(self):
        arguments = ['cl.exe', '-DNMSDK_AXONE_CORPUS_ROOT="C:/Projects/axp7-bbbbbbbbbbbb-01"', r'/IC:\SDK Path\include']
        result = check_compiler_response(arguments, subprocess.list2cmdline(arguments[1:])+'\n')
        self.assertTrue(result['final_newline_checked']); self.assertFalse(result['compiler_executed'])

    def test_03_changed_missing_extra_or_embedded_newline_is_refused(self):
        arguments = ['cl.exe', '/O2', '/Iinclude']; text = subprocess.list2cmdline(arguments[1:])+'\n'
        for changed in (text.rstrip('\n'), text+'\n', text.replace('/O2', '/Od'), text.replace(' ', '\n', 1)):
            with self.subTest(value=changed), self.assertRaises(ValueError): check_compiler_response(arguments, changed)

    def test_04_argument_injection_or_non_text_input_is_refused(self):
        for arguments, text in ((['cl.exe', '/O2\nextra'], '/O2\nextra\n'), (['cl.exe'], '\n'),
                                (['cl.exe', '/O2'], b'/O2\n')):
            with self.subTest(), self.assertRaises(ValueError): check_compiler_response(arguments, text)


if __name__ == '__main__': unittest.main()
