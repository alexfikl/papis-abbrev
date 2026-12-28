# SPDX-FileCopyrightText: 2024 Alexandru Fikl <alexfikl@gmail.com>
# SPDX-License-Identifier: MIT

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path


def test_pyiso4() -> None:
    from pyiso4.ltwa import Abbreviate

    abbrev = Abbreviate.create()
    result = abbrev("Journal of Computational Physics", remove_part=True)
    assert result == "J. Comput. Phys."  # spell: disable


def test_latex_encoding() -> None:
    from pyiso4.ltwa import Abbreviate

    # NOTE: pyiso4 will not handle the escaped \&, but our code will

    abbrev = Abbreviate.create()
    result = abbrev(r"Computers \& Mathematics With Applications", remove_part=True)
    assert result == r"Comput.\& Math. Appl."  # spell: disable

    from papis_abbrev.command import abbreviate

    (result,) = abbreviate([{"journal": r"Computers \& Mathematics With Applications"}])
    assert result["journal_abbrev"] == "Comput. Math. Appl."  # spell: disable


def test_bibtex_title_braces(tmp_path: Path) -> None:
    from click.testing import CliRunner

    from papis_abbrev.command import cli

    bibfile = tmp_path / "refs.bib"
    bibfile.write_text(
        "@article{plain, title = {Another paper}}\n"
        "@article{fiat, title = {{FIAT}: {A} finite element library},\n"
        "  journal = {Journal of Computational Physics}}\n",
        encoding="utf-8",
    )
    result = CliRunner().invoke(cli, ["bibtex", str(bibfile)])

    assert result.exit_code == 0, result.output
    assert "title = {Another paper}" in result.output
    assert "title = {{FIAT}: {A} finite element library}" in result.output
    assert "journal = {J. Comput. Phys.}" in result.output  # spell: disable


def test_bibtex_duplicate_keys(tmp_path: Path) -> None:
    from click.testing import CliRunner

    from papis.bibtex import bibtex_to_dict
    from papis_abbrev.command import cli

    bibfile = tmp_path / "refs.bib"
    bibfile.write_text(
        "@article{same, title = {A {B}}, year = 2001}\n"
        "@article{same, title = {{A} B}, year = 2002}\n",
        encoding="utf-8",
    )
    result = CliRunner().invoke(cli, ["bibtex", str(bibfile)])

    assert result.exit_code == 0, result.output
    assert "title = {A {B}}" in result.output
    # bibtexparser 2.x discards the duplicate before Papis imports it.
    if len(bibtex_to_dict(str(bibfile))) == 2:
        assert "title = {{A} B}" in result.output


def test_bibtex_title_conversion(tmp_path: Path) -> None:
    from papis.bibtex import bibtex_to_dict
    from papis_abbrev.command import from_bibtex, restore_title_braces

    bibfile = tmp_path / "refs.bib"
    bibfile.write_text(
        "@article{missing, year = 2001}\n"
        "@article{empty, title = {{}}}\n"
        r"@article{tex, title = {{A} \textit{Case} \& {B}}}"
        "\n"
        "@article{nested, title = {{{FIAT}}: {A} {{nested {B}}} test}}\n"
        "@article{spaces, title = {{A}  \n    title    with {B} text}}\n",
        encoding="utf-8",
    )
    docs = [from_bibtex(d) for d in bibtex_to_dict(str(bibfile))]
    before = [doc.get("title") for doc in docs]
    restore_title_braces(docs, str(bibfile))

    assert [doc.get("title") for doc in docs[:3]] == before[:3]
    assert docs[3]["title"] == "{{FIAT}}: {A} {{nested {B}}} test"
    assert isinstance(before[4], str)
    assert docs[4]["title"] == before[4].replace("A", "{A}").replace("B", "{B}")


def test_bibtex_incomplete_documents(tmp_path: Path) -> None:
    from papis_abbrev.command import from_bibtex, restore_title_braces

    bibfile = tmp_path / "refs.bib"
    bibfile.write_text(
        "@article{a, title = {{A}}}\n"
        "@article{b, title = {{B}}}\n"
        "@article{c, title = {{123}}}\n",
        encoding="utf-8",
    )
    docs = [
        from_bibtex({"title": "A"}),
        from_bibtex({"ref": "b", "title": None}),
        from_bibtex({"ref": "c", "title": 123}),
    ]
    restore_title_braces(docs, str(bibfile))

    assert [doc.get("title") for doc in docs] == ["A", None, 123]
