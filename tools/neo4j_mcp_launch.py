"""Launch mcp-neo4j-cypher (always read-only) under Windows Smart App Control.

Smart App Control on this machine blocks the unsigned pywin32 DLLs. The MCP
SDK imports pywin32 only for its *client* stdio helper (Job Objects for child
processes it spawns), and that helper already degrades gracefully when the
modules are falsy (`if not win32job: ...`). We register falsy placeholders
before importing the server; server-side behaviour is unchanged.

Run with the dedicated tool venv (D:\\Tools\\neo4j-mcp-py\\venv), never the
project venv. Connection settings come from NEO4J_* environment variables.
"""
import sys


class _Unavailable:
    """Falsy stand-in for a pywin32 module blocked by Application Control."""

    def __init__(self, name):
        self.__name__ = name

    def __bool__(self):
        return False

    def __getattr__(self, attr):
        raise AttributeError(f'{self.__name__} unavailable (blocked by Smart App Control): {attr}')


for _name in ('pywintypes', 'win32api', 'win32con', 'win32job'):
    sys.modules.setdefault(_name, _Unavailable(_name))

# Defence in depth: read-only regardless of environment configuration.
if '--read-only' not in sys.argv:
    sys.argv.append('--read-only')

from mcp_neo4j_cypher import main  # noqa: E402

if __name__ == '__main__':
    main()
