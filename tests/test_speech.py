"""Bangla helpers: chunking, invented-tail removal, script matching.   python3 tests/test_speech.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import speech  # noqa: E402


def W(*rows):
    return [{'text': t, 'start': a, 'end': b} for t, a, b in rows]


class Speech(unittest.TestCase):
    def test_chunks_split_only_at_pauses(self):
        r = [(0, 8), (9, 17), (18, 27)]
        self.assertEqual(speech.chunks(r, 20), [[(0, 8), (9, 17)], [(18, 27)]])

    def test_invented_tail_is_dropped(self):   # times taken from a real run
        ws = W(('জল', 4.49, 4.85), ('বেরোচ্ছে।', 5.33, 6.11), ('প্রধান', 6.11, 7.19), ('অতিথি', 7.19, 30.25))
        self.assertEqual([w['text'] for w in speech.clean_words(ws, [(0.4, 6.27)])], ['জল', 'বেরোচ্ছে।'])

    def test_start_in_a_pause_moves_to_the_speech(self):
        ws = speech.clean_words(W(('যদিও', 0.0, 1.3)), [(0.68, 3.0)])
        self.assertEqual(ws[0]['start'], 0.68)

    def test_script_spelling_and_english_words_win(self):
        heard = W(('ভিডিও', 0, .5), ('ক্লড', .5, 1), ('দিয়ে', 1, 1.4), ('প্রথমবার', 1.4, 2))
        out = speech.align('ভিডিও Claude দিয়ে, প্রথম বার।', heard)
        self.assertEqual([(w['text'], w['start']) for w in out][:4], [('ভিডিও', 0), ('Claude', .5), ('দিয়ে,', 1), ('প্রথম', 1.4)])
        self.assertEqual([w['check'] for w in out], [False, True, False, False, False])

    def test_unheard_script_word_is_flagged(self):
        out = speech.align('এক দুই তিন', W(('এক', 0, .4), ('তিন', .8, 1.2)))
        self.assertEqual((out[1]['start'], out[1]['check']), (.4, True))


if __name__ == '__main__':
    unittest.main()
