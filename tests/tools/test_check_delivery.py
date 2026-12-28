import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

COMPLETE = """## Card

Cards: 1.1 e 1.2

## O que muda e por quê

Entrega a fundação.

## Critérios de aceite

- [x] 1.2 CA-01: execução vermelha no PR de teste
- [X] **CA-02** · 40 segundos

## Testes executados

`uv run python tools/check.py`: verde

## Antes e depois

Antes não havia conferência.

## O que não foi verificado

Nada pendente.

## Conferência

- [x] Nenhum segredo ou dado real
"""


def check(tmp_path: Path, body: str | None) -> subprocess.CompletedProcess[str]:
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"body": body}}), encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(ROOT / "tools/check_delivery.py"), str(event)],
        capture_output=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.parametrize("body", [COMPLETE, COMPLETE.replace("\n", "\r\n")])
def test_aceita_descricao_completa(tmp_path: Path, body: str) -> None:
    result = check(tmp_path, body)
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("Cards: 1.1 e 1.2", "Card:", "Card: informe o número"),
        ("Cards: 1.1 e 1.2", "<!-- 1.2 -->", "Card: seção vazia ou ausente"),
        ("- [X] **CA-02**", "- [ ] **CA-02**", "Critérios de aceite: itens sem marcar: 1"),
        ("## Critérios de aceite", "## Outro", "Critérios de aceite: nenhum critério marcado"),
        ("`uv run python tools/check.py`: verde", "", "Testes executados: seção vazia ou ausente"),
        ("- [x] Nenhum segredo", "- [ ] Nenhum segredo", "Conferência: itens sem marcar: 1"),
        ("- [x] Nenhum segredo ou dado real", "ok", "Conferência: nenhum item marcado"),
    ],
)
def test_recusa_e_diz_o_que_falta(tmp_path: Path, old: str, new: str, message: str) -> None:
    assert old in COMPLETE
    result = check(tmp_path, COMPLETE.replace(old, new))
    assert result.returncode == 1
    assert message in result.stdout


def test_recusa_criterio_marcado_sem_prova(tmp_path: Path) -> None:
    body = COMPLETE.replace("- [x] 1.2 CA-01: execução vermelha no PR de teste", "- [x] CA-01:")
    result = check(tmp_path, body.replace("- [X] **CA-02** · 40 segundos", ""))
    assert result.returncode == 1
    assert "nenhum critério marcado com a prova" in result.stdout


@pytest.mark.parametrize("body", [None, "", "<!-- comentário sem fim\n" + COMPLETE])
def test_recusa_descricao_sem_texto_visivel(tmp_path: Path, body: str | None) -> None:
    result = check(tmp_path, body)
    assert result.returncode == 1
    assert result.stdout.count("seção vazia ou ausente") == 7


def test_o_modelo_tem_todas_as_secoes_e_nao_passa_sem_preencher(tmp_path: Path) -> None:
    template = (ROOT / ".github/pull_request_template.md").read_text(encoding="utf-8")
    result = check(tmp_path, template)
    assert result.returncode == 1
    assert "Card: informe o número" in result.stdout
    assert "Critérios de aceite: nenhum critério marcado" in result.stdout
    assert "Testes executados: seção vazia ou ausente" in result.stdout
    titles = [line for line in template.splitlines() if line.startswith("## ")]
    assert titles == [line for line in COMPLETE.splitlines() if line.startswith("## ")]


def test_nao_repete_no_log_o_texto_do_pr(tmp_path: Path) -> None:
    body = COMPLETE.replace("- [x] Nenhum segredo", "- [ ] ::error::plantado")
    result = check(tmp_path, body)
    assert result.returncode == 1
    assert "plantado" not in result.stdout + result.stderr
