"""Journalisation, avec masquage des clés API dans tout ce qui est affiché."""

import logging
import re

# Les clés TTN ont la forme NNSXS.<identifiant>.<secret>.
_TTN_KEY_PATTERN = re.compile(r"NNSXS\.[A-Za-z0-9]+\.[A-Za-z0-9]+")
_LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s : %(message)s"


class RedactSecretsFilter(logging.Filter):
    """Remplace les clés TTN et les secrets connus par « *** »."""

    def __init__(self, secrets: list[str] | None = None) -> None:
        super().__init__()
        # Trop courte, une valeur masquerait des mots ordinaires.
        self._secrets = [secret for secret in (secrets or []) if len(secret) >= 8]

    def redact(self, text: str) -> str:
        text = _TTN_KEY_PATTERN.sub("NNSXS.***", text)
        for secret in self._secrets:
            text = text.replace(secret, "***")
        return text

    def filter(self, record: logging.LogRecord) -> bool:
        # Le message et la trace d'exception éventuelle sont nettoyés.
        record.msg = self.redact(record.getMessage())
        record.args = None
        if record.exc_info and not record.exc_text:
            record.exc_text = logging.Formatter().formatException(record.exc_info)
        if record.exc_text:
            record.exc_text = self.redact(record.exc_text)
        return True


def setup_logging(secrets: list[str] | None = None) -> None:
    """Un seul affichage filtré, pour l'application et pour uvicorn."""
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(_LOG_FORMAT, "%H:%M:%S"))
    handler.addFilter(RedactSecretsFilter(secrets))

    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(logging.INFO)

    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers[:] = []
        uvicorn_logger.propagate = True  # passe par notre filtre
