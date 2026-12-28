import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

import pytest

from .file_rules import violations

ROOT = Path(__file__).resolve().parents[2]
MODULE = "src/conciliador/modules"


def test_o_projeto_respeita_as_regras_por_arquivo() -> None:
    files = [f for folder in ("src", "tools") for f in (ROOT / folder).rglob("*.py")]
    assert files
    found = [
        violation
        for file in files
        for violation in violations(
            PurePosixPath(file.relative_to(ROOT).as_posix()), file.read_text(encoding="utf-8")
        )
    ]
    assert found == []


@pytest.mark.parametrize(
    ("path", "source"),
    [
        (f"{MODULE}/ingestion/x.py", "from conciliador.modules.ledger.repository import save"),
        (f"{MODULE}/ingestion/x.py", "from conciliador.modules.ledger import repository"),
        (f"{MODULE}/ingestion/x.py", "from ..ledger.repository import save"),
        (f"{MODULE}/ingestion/x.py", "def f():\n    import conciliador.modules.ledger.rules"),
        ("src/conciliador/entrypoints/x.py", "from conciliador.modules.ledger import repository"),
        (f"{MODULE}/ledger/rules.py", "import psycopg"),
        (f"{MODULE}/ledger/rules.py", "from conciliador.shared import clock"),
        (f"{MODULE}/ledger/rules.py", "from conciliador.shared.database import connect"),
        (f"{MODULE}/ledger/rules.py", "import conciliador.shared"),
        (f"{MODULE}/ledger/rules.py", "from . import repository"),
        (f"{MODULE}/ledger/post.py", "import boto3"),
        (f"{MODULE}/ledger/repository.py", "from .post import post_entry"),
        ("tools/generator/x.py", "from conciliador.contracts import Order"),
    ],
)
def test_aponta_violacao_plantada(path: str, source: str) -> None:
    assert violations(PurePosixPath(path), source)


@pytest.mark.parametrize(
    ("path", "source"),
    [
        (f"{MODULE}/ingestion/x.py", "from conciliador.modules.ledger import post_entry"),
        (f"{MODULE}/ledger/post.py", "from .repository import save"),
        (f"{MODULE}/ledger/rules.py", "from decimal import Decimal"),
        (f"{MODULE}/ledger/rules.py", "from conciliador.shared.errors import DomainError"),
        (f"{MODULE}/ledger/repository.py", "from .rules import Entry"),
        ("src/conciliador/shared/storage.py", "import boto3"),
        ("tools/generator/x.py", "import random"),
    ],
)
def test_aceita_import_permitido(path: str, source: str) -> None:
    assert violations(PurePosixPath(path), source) == []


FORBIDDEN = [
    ("modules/ledger", "modules.records"),
    ("modules/records", "modules.ledger"),
    ("modules/ledger", "modules.ingestion"),
    ("modules/ingestion", "modules.reconciliation"),
    ("modules/reconciliation", "entrypoints"),
    ("shared", "modules.ledger"),
    ("contracts", "shared"),
]
ALLOWED = ("modules/ingestion", "modules.ledger")

type LintResults = dict[tuple[str, str], subprocess.CompletedProcess[str]]


@pytest.fixture(scope="module")
def lint_results(tmp_path_factory: pytest.TempPathFactory) -> LintResults:
    """Cada caso roda na própria cópia do projeto, todos ao mesmo tempo."""
    cases = [*FORBIDDEN, ALLOWED]
    folders = [tmp_path_factory.mktemp("lint") for _ in cases]
    with ThreadPoolExecutor() as pool:
        results = pool.map(lambda folder, case: lint_with(folder, *case), folders, cases)
        return dict(zip(cases, results, strict=True))


@pytest.mark.parametrize("case", FORBIDDEN)
def test_import_linter_recusa_modulo_proibido(
    lint_results: LintResults, case: tuple[str, str]
) -> None:
    result = lint_results[case]
    assert result.returncode == 1, result.stdout
    assert f"conciliador.{case[0].replace('/', '.')}.planted ->" in result.stdout


def test_import_linter_aceita_modulo_permitido(lint_results: LintResults) -> None:
    result = lint_results[ALLOWED]
    assert result.returncode == 0, result.stdout


def lint_with(folder: Path, importer: str, imported: str) -> subprocess.CompletedProcess[str]:
    """Roda o import-linter em uma cópia do projeto com um import a mais."""
    shutil.copytree(ROOT / "src", folder / "src")
    shutil.copy(ROOT / "pyproject.toml", folder)
    planted = folder / "src/conciliador" / importer / "planted.py"
    planted.write_text(f"import conciliador.{imported}\n", encoding="utf-8")
    return subprocess.run(
        [Path(sys.executable).with_name("lint-imports"), "--no-cache"],
        cwd=folder,
        env={**os.environ, "PYTHONPATH": str(folder / "src"), "PYTHONUTF8": "1"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
