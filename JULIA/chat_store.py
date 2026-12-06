"""Private atomic chat history; Memvid knowledge remains managed by aten-ia."""
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
import uuid


class ChatStore:
    def __init__(self, path):
        self.path = Path(path)
        self.messages = []
        self.legacy_imported = False
        self._load()

    def _load(self):
        if not self.path.exists():
            return
        value = json.loads(self.path.read_text(encoding='utf-8'))
        if value.get('version') != 1 or not isinstance(value.get('messages'), list):
            raise ValueError('El historial tiene un formato no compatible; no se ha sobrescrito')
        self.messages = value['messages']
        self.legacy_imported = bool(value.get('legacy_imported', False))

    def append(self, role, text, **metadata):
        if role not in ('user', 'assistant', 'tool', 'error') or not isinstance(text, str):
            raise ValueError('Mensaje de historial no válido')
        message = {'id': str(uuid.uuid4()), 'role': role, 'text': text,
                   'timestamp': datetime.now(timezone.utc).isoformat(), **metadata}
        updated = self.messages + [message]
        self._save(updated, self.legacy_imported)
        self.messages = updated
        return message

    def import_legacy(self, messages):
        if self.legacy_imported:
            return False
        # The JSON index and the .mv2 store can contain the same exchange.
        # Remove one matching occurrence per legacy message instead of
        # duplicating history on the first start after an upgrade.
        existing = Counter((m.get('role'), m.get('text')) for m in self.messages)
        imported = []
        for item in messages:
            role, text = item.get('role'), item.get('text')
            if role not in ('user', 'assistant') or not isinstance(text, str):
                continue
            key = (role, text)
            if existing[key]:
                existing[key] -= 1
                continue
            imported.append({'id': str(uuid.uuid4()), 'role': role, 'text': text,
                             'timestamp': item.get('timestamp', ''), 'source': 'memvid'})
        updated = imported + self.messages
        self._save(updated, True)
        self.messages = updated
        self.legacy_imported = True
        return bool(imported)

    def _save(self, updated, legacy_imported):
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd, tmp = tempfile.mkstemp(prefix='.chat-', dir=self.path.parent)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump({'version': 1, 'messages': updated, 'legacy_imported': legacy_imported}, f, ensure_ascii=False)
                f.write('\n')
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.path)
            dir_fd = os.open(self.path.parent, os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
