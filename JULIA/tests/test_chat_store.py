from pathlib import Path
import json
import os
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from chat_store import ChatStore


class ChatStoreTests(unittest.TestCase):
    def test_restore_order_metadata_and_private_permissions(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'history.json'
            store = ChatStore(path)
            first = store.append('user', '¿Qué temperatura tiene mi ordenador?')
            store.append('tool', 'CPU: 42 °C', tool='temperature')
            restored = ChatStore(path)
            self.assertEqual([m['role'] for m in restored.messages], ['user', 'tool'])
            self.assertEqual(restored.messages[0]['id'], first['id'])
            self.assertEqual(restored.messages[1]['tool'], 'temperature')
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_corrupt_file_never_gets_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'history.json'
            path.write_text('{broken')
            with self.assertRaises(json.JSONDecodeError):
                ChatStore(path)
            self.assertEqual(path.read_text(), '{broken')

    def test_failed_replace_preserves_existing_history(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'history.json'
            store = ChatStore(path)
            store.append('user', 'primero')
            with patch('chat_store.os.replace', side_effect=OSError('disco lleno')):
                with self.assertRaises(OSError):
                    store.append('assistant', 'segundo')
            self.assertEqual([m['text'] for m in ChatStore(path).messages], ['primero'])
            self.assertEqual(len(store.messages), 1)

    def test_legacy_import_skips_messages_already_in_index(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'history.json'
            store = ChatStore(path)
            store.append('user', 'hola')
            store.append('assistant', 'buenas')
            legacy = [{'role': 'user', 'text': 'hola'},
                      {'role': 'assistant', 'text': 'buenas'},
                      {'role': 'user', 'text': 'nuevo'}]
            self.assertTrue(store.import_legacy(legacy))
            self.assertEqual([m['text'] for m in store.messages], ['nuevo', 'hola', 'buenas'])

    def test_legacy_import_is_ordered_and_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'history.json'
            store = ChatStore(path)
            store.append('user', 'mensaje nuevo')
            legacy = [{'role': 'user', 'text': 'mensaje anterior', 'timestamp': '2026-01-01T10:00:00+00:00'}]
            self.assertTrue(store.import_legacy(legacy))
            self.assertEqual([m['text'] for m in store.messages], ['mensaje anterior', 'mensaje nuevo'])
            restored = ChatStore(path)
            self.assertFalse(restored.import_legacy(legacy))
            self.assertEqual(len(restored.messages), 2)


if __name__ == '__main__':
    unittest.main()
