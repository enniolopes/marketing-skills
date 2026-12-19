import json
import os
import tempfile
import unittest
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[3]
ROOT = REPO_ROOT / "skills" / "branding-studio"
sys.path.insert(0, str(ROOT / "scripts"))

import asset_checks
import book_checks
import validate_structure


BOOK = """<!doctype html><html lang="pt-BR"><head><title>Manual</title>
<style>
@font-face {{ font-family: X; src: url(data:font/woff2;base64,AAAA); }}
@media print {{ body {{ margin: 0; }} }}
.cover {{ background: url("logo/marca.svg"); }}
</style></head><body>
<img src="logo/marca.svg" alt="Marca principal">
<img srcset="foto/prato.jpg 1x, foto/prato%202x.jpg 2x" src="foto/prato.jpg" alt="Prato">
<a href="logo/marca.svg" download>Baixar</a>
<a href="https://example.org/licenca">Licença</a>
{extra}
</body></html>"""

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10"/></svg>'


def write_package(root: Path, extra: str = "", orphan: bool = False, contract: bool = False):
    (root / "logo").mkdir()
    (root / "foto").mkdir()
    (root / "logo" / "marca.svg").write_text(SVG)
    (root / "foto" / "prato.jpg").write_bytes(b"\xff\xd8\xff")
    (root / "foto" / "prato 2x.jpg").write_bytes(b"\xff\xd8\xff")
    (root / "index.html").write_text(BOOK.format(extra=extra))
    if orphan:
        (root / "foto" / "antiga.jpg").write_bytes(b"\xff\xd8\xff")
    if contract:
        (root / "brand-spec.json").write_text(json.dumps({"meta": {"schema_version": 5}}))
        (root / "brand-report.md").write_text("# report\n")


def valid_spec():
    spec = json.loads((ROOT / "templates" / "brand-spec.template.json").read_text())
    spec["meta"].update({"brand_name": "Northstar", "tier": "full", "touchpoints": ["website"]})
    spec["strategy"]["brand_job"]["statement"] = "Make a complex product legible to technical buyers."
    spec["strategy"]["audience"].update({"primary": "Technical operations leaders.", "language": "en"})
    spec["strategy"]["offer_truth"] = {
        "statement": "The product exposes operational structure from workflow data.",
        "basis": "Product documentation, section 2.",
    }
    spec["strategy"]["alternatives"] = ["manual analysis"]
    spec["strategy"]["position"]["statement"] = "Operational clarity without another generic AI layer."
    spec["strategy"]["right_to_win"]["statement"] = "Domain-specific workflow data."
    spec["strategy"]["desired_meaning"] = "Precise operational clarity."
    spec["creative_direction"].update({
        "thesis": "Reveal the hidden operating layer.",
        "principles": ["Reveal structure progressively."],
        "signature": "Layered reveal behavior.",
    })
    spec["book"]["readers"] = [
        {"role": "Owner", "language": "en", "tasks": ["Approve a new touchpoint", "Brief an agency"]},
        {"role": "Designer", "language": "en", "tasks": ["Build a landing page", "Export the logo for print"]},
    ]
    spec["visual"] = {
        "logo": {"production": {"status": "final", "master_format": "svg", "master_path": "assets/logo.svg"}},
        "tokens": {"color": {"ink": {"$type": "color", "$value": "#101010", "name": "Ink"}}},
    }
    return spec


class BrandingStudioScriptTests(unittest.TestCase):
    def test_sparse_contract_is_valid(self):
        spec = valid_spec()
        spec["meta"]["version"] = "2.3.0"
        self.assertEqual(validate_structure.validate(spec)["verdict"], "STRUCTURALLY_VALID")

    def test_template_declares_current_schema(self):
        spec = json.loads((ROOT / "templates" / "brand-spec.template.json").read_text())
        self.assertEqual(spec["meta"]["schema_version"], validate_structure.SCHEMA_VERSION)

    def test_audience_language_is_required(self):
        spec = valid_spec()
        del spec["strategy"]["audience"]["language"]
        self.assertEqual(validate_structure.validate(spec)["verdict"], "STRUCTURALLY_INVALID")

    def test_provisional_contract_may_omit_strategy_hypotheses(self):
        spec = valid_spec()
        spec["meta"]["tier"] = "provisional"
        spec["visual"]["logo"]["production"]["status"] = "concept"
        del spec["strategy"]["position"]
        del spec["strategy"]["right_to_win"]
        del spec["strategy"]["desired_meaning"]
        spec["creative_direction"]["criteria"] = ["Reads as a named person answering, not software."]
        report = validate_structure.validate(spec)
        self.assertEqual(report["verdict"], "STRUCTURALLY_VALID")
        self.assertEqual(sum("required before tier full" in w for w in report["warnings"]), 3)

    def test_full_contract_requires_strategy_fields(self):
        spec = valid_spec()
        del spec["strategy"]["right_to_win"]
        report = validate_structure.validate(spec)
        self.assertEqual(report["verdict"], "STRUCTURALLY_INVALID")
        self.assertTrue(any("full-tier contract field missing: strategy.right_to_win" in f for f in report["failures"]))

    def test_book_readers_are_validated(self):
        spec = valid_spec()
        del spec["book"]
        self.assertEqual(validate_structure.validate(spec)["verdict"], "STRUCTURALLY_VALID")

        spec = valid_spec()
        del spec["book"]["readers"][1]
        self.assertIn("book.readers must list two to five readers", validate_structure.validate(spec)["failures"])

        spec = valid_spec()
        spec["book"]["readers"][0]["tasks"] = ["Approve a new touchpoint"]
        spec["book"]["readers"][1]["language"] = "english"
        failures = validate_structure.validate(spec)["failures"]
        self.assertIn("book.readers[0].tasks must list two to six tasks", failures)
        self.assertIn("book.readers[1].language must be a BCP 47 tag", failures)

    def test_ledger_blocks_are_rejected(self):
        spec = valid_spec()
        spec["evidence"] = [{"id": "E-001", "claim": "x", "kind": "fact", "source": "y", "status": "active"}]
        spec["open_questions"] = ["Confirm the green."]
        report = validate_structure.validate(spec)
        self.assertEqual(report["verdict"], "STRUCTURALLY_INVALID")
        self.assertTrue(any("evidence, open_questions" in f for f in report["failures"]))

    def test_final_logo_requires_a_master(self):
        spec = valid_spec()
        del spec["visual"]["logo"]["production"]["master_path"]
        self.assertEqual(validate_structure.validate(spec)["verdict"], "STRUCTURALLY_INVALID")

    def test_schema_4_contract_is_legacy_with_warning(self):
        legacy = valid_spec()
        legacy["meta"]["schema_version"] = 4
        del legacy["strategy"]["audience"]["language"]
        legacy["evidence"] = [{
            "id": "E-001", "claim": "x", "kind": "fact", "source": "y", "status": "superseded",
        }]
        legacy["strategy"]["offer_truth"]["evidence_refs"] = ["E-001"]
        report = validate_structure.validate(legacy)
        self.assertEqual(report["verdict"], "STRUCTURALLY_VALID")
        self.assertTrue(any("legacy schema 4" in w for w in report["warnings"]))

    def test_schema_4_evidence_references_must_resolve(self):
        legacy = valid_spec()
        legacy["meta"]["schema_version"] = 4
        legacy["evidence"] = [{"id": "E-001", "claim": "x", "kind": "fact", "source": "y", "status": "active"}]
        legacy["strategy"]["offer_truth"]["evidence_refs"] = ["E-999"]
        self.assertEqual(validate_structure.validate(legacy)["verdict"], "STRUCTURALLY_INVALID")

    def test_pre_schema_contract_remains_operable(self):
        legacy = {
            "meta": {"version": "3.0.0", "tier": "full", "touchpoints": ["web"]},
            "research": {"findings": []},
            "visual": {"typography": {"hierarchy": {"mode": "custom", "rules": ["Explicit relationship"]}}},
        }
        self.assertEqual(validate_structure.validate(legacy)["verdict"], "STRUCTURALLY_VALID")

    def test_self_contained_package_is_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp))
            report = book_checks.inspect_folder(tmp)
        self.assertEqual(report["verdict"], "PACKAGE_VALID", report["failures"])
        self.assertTrue(any("lang=pt-BR" in p for p in report["passed"]))

    def test_flag_words_warn_only_outside_example_elements(self):
        extra = ('<p>Nossa marca é única e elegante! Use 24 px de margem.</p>'
                 '<blockquote>Única no mercado! Elegante como você.</blockquote>'
                 '<figure><img src="logo/marca.svg" alt="Errado"><figcaption>Errado: logo inovador esticado</figcaption></figure>')
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp), extra=extra)
            report = book_checks.inspect_folder(tmp)
        self.assertEqual(report["verdict"], "PACKAGE_VALID", report["failures"])
        flagged = [w for w in report["warnings"] if "flag words" in w]
        self.assertEqual(len(flagged), 1)
        self.assertIn("única×1", flagged[0])
        self.assertIn("elegante×1", flagged[0])
        self.assertNotIn("inovador", flagged[0])
        self.assertTrue(any("1 exclamation mark" in w for w in report["warnings"]))

    def test_missing_lang_warns_but_does_not_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp))
            html = (Path(tmp) / "index.html").read_text().replace('<html lang="pt-BR">', "<html>")
            (Path(tmp) / "index.html").write_text(html)
            report = book_checks.inspect_folder(tmp)
        self.assertEqual(report["verdict"], "PACKAGE_VALID", report["failures"])
        self.assertTrue(any("no <html lang>" in w for w in report["warnings"]))
        self.assertEqual(report["counts"]["images"], 2)

    def test_package_defects_are_each_named(self):
        extra = (
            '<script src="app.js"></script>'
            '<link rel="stylesheet" href="https://fonts.example/css">'
            '<img src="/foto/prato.jpg">'
            '<img src="foto/nada.jpg" alt="">'
        )
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp), extra=extra, orphan=True, contract=True)
            report = book_checks.inspect_folder(tmp)
        self.assertEqual(report["verdict"], "PACKAGE_INVALID")
        joined = "\n".join(report["failures"])
        for expected in ("scripts found", "external requests", "absolute paths",
                         "unresolved references", "without alt", "contract served",
                         "report served", "never reaches"):
            self.assertIn(expected, joined)
        self.assertTrue(any("empty alt" in w for w in report["warnings"]))

    def test_long_instruction_sentence_warns(self):
        long_rule = "Use " + " ".join(f"palavra{i}" for i in range(24)) + "."
        extra = f"<h2>Usar o logo</h2><p>Deixe 24 px de margem. {long_rule}</p><blockquote>{long_rule}</blockquote>"
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp), extra=extra)
            report = book_checks.inspect_folder(tmp)
        self.assertEqual(report["verdict"], "PACKAGE_VALID", report["failures"])
        found = [w for w in report["warnings"] if "over 20 words" in w]
        self.assertEqual(len(found), 1, report["warnings"])
        self.assertIn("1 instruction sentence", found[0])

    def test_sentence_split_across_inline_tags_is_one_sentence(self):
        extra = "<p>Use <strong>sempre</strong> o arquivo <code>marca.svg</code> no topo.</p>"
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp), extra=extra)
            text = book_checks.instruction_text(tmp)
        self.assertIn("Use sempre o arquivo `marca.svg` no topo.", text)

    def test_code_is_shown_to_the_text_judge_but_not_counted_as_instruction(self):
        extra = ("<p>Aplique <code>--cor-fundo</code>, nunca <code>elegante</code>.</p>"
                 "<blockquote>Frase de exemplo com <code>codigo</code>.</blockquote><pre>bloco inteiro</pre>")
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp), extra=extra)
            text = book_checks.instruction_text(tmp)
            report = book_checks.inspect_folder(tmp)
        self.assertIn("Aplique `--cor-fundo`, nunca `elegante`.", text)
        self.assertNotIn("exemplo", text)
        self.assertNotIn("bloco inteiro", text)
        self.assertFalse(any("flag words" in w for w in report["warnings"]), report["warnings"])

    def test_repeated_sentences_are_left_to_the_text_judge(self):
        rule = "Deixe sempre uma margem de 24 px em volta do logo."
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp), extra=f"<p>{rule}</p><ul><li>{rule}</li></ul>")
            report = book_checks.inspect_folder(tmp)
        self.assertFalse(any("repeated" in w for w in report["warnings"]), report["warnings"])

    def test_filler_marker_shown_as_code_in_the_assistant_file_is_not_flagged(self):
        llms = "# Marca\n\nDado que falta: escreva `[DADO A CONFIRMAR: o quê]`.\n\n```\n[a definir]\n```\n"
        with tempfile.TemporaryDirectory() as tmp:
            report = self._package_with_assistant_file(tmp, llms)
        self.assertFalse(any("pending or filler" in w for w in report["warnings"]), report["warnings"])

    def test_phrasing_elements_never_split_a_word_or_a_sentence(self):
        extra = ("<p><strong>Uma vez.</strong>Abra marca.<b>svg</b> da Mega<b>Rede</b> com CO<sub>2</sub>.</p>"
                 "<p>Exporte em logo.<b>SVG</b> e re<ins>design</ins>.</p>"
                 "<p><span>Use a marca.</span><span>(Sempre.)</span></p>"
                 "<h2>Guia<br>da marca</h2>")
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp), extra=extra)
            text = book_checks.instruction_text(tmp)
        self.assertIn("Uma vez. Abra marca.svg da MegaRede com CO2.", text)
        self.assertIn("Exporte em logo.SVG e redesign.", text)
        self.assertIn("Use a marca. (Sempre.)", text)
        self.assertIn("## Guia da marca", text)

    def test_stacked_inline_elements_do_not_glue_sentences(self):
        extra = "<p><span>01</span><span>Use o logo uma vez.</span><span>Deixe a margem</span>, sempre.</p>"
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp), extra=extra)
            text = book_checks.instruction_text(tmp)
        self.assertIn("01 Use o logo uma vez. Deixe a margem, sempre.", text)

    def test_filler_marker_warns(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp), extra="<p>Telefone: [a definir]. Lorem ipsum dolor. A grade ajuda a definir o tamanho em todo material.</p><h2>PARA TODO MATERIAL</h2>")
            report = book_checks.inspect_folder(tmp)
        self.assertEqual(report["verdict"], "PACKAGE_VALID", report["failures"])
        found = [w for w in report["warnings"] if "pending or filler" in w]
        self.assertEqual(len(found), 1, report["warnings"])
        self.assertIn("[a definir]×1", found[0])
        self.assertIn("lorem ipsum×1", found[0])
        self.assertNotIn("TODO", found[0])

    def test_instruction_text_is_extracted_by_section(self):
        extra = ("<h2>Usar o logo</h2><p>Use o arquivo marca.svg.</p>"
                 "<figure><figcaption>Errado: logo esticado</figcaption></figure>"
                 "<h2>Escolher as cores</h2><ul><li>Use verde no fundo.</li></ul>")
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp), extra=extra)
            text = book_checks.instruction_text(tmp)
        logo, cores = text.index("## Usar o logo"), text.index("## Escolher as cores")
        self.assertLess(logo, text.index("Use o arquivo marca.svg."))
        self.assertLess(text.index("Use o arquivo marca.svg."), cores)
        self.assertLess(cores, text.index("Use verde no fundo."))
        self.assertNotIn("esticado", text)

    def test_missing_assistant_instructions_warns(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp))
            report = book_checks.inspect_folder(tmp)
        self.assertEqual(report["verdict"], "PACKAGE_VALID", report["failures"])
        self.assertTrue(any("no assistant instructions" in w for w in report["warnings"]), report["warnings"])

    def _package_with_assistant_file(self, tmp, llms):
        book = ('<link rel="describedby" href="llms.txt"><style>:root { --cor-fundo: #1F6E43; }</style>'
                "<p>Versão 2.1.0. Use Verde Rede #1f6e43 no fundo.</p>")
        write_package(Path(tmp), extra=book)
        (Path(tmp) / "llms.txt").write_text(llms)
        return book_checks.inspect_folder(tmp)

    def test_assistant_instructions_that_project_the_book_pass(self):
        llms = ("# Marca\n\n> Versão 2.1.0\n\nFundo: `--cor-fundo` #1F6E43.\n\n"
                "## Arquivos\n\n- [Marca](logo/marca.svg): símbolo\n- [Licença](https://example.org/licenca)\n")
        with tempfile.TemporaryDirectory() as tmp:
            report = self._package_with_assistant_file(tmp, llms)
        self.assertEqual(report["verdict"], "PACKAGE_VALID", report["failures"])
        self.assertTrue(any("assistant instructions" in p for p in report["passed"]), report["passed"])
        self.assertFalse(any("no assistant instructions" in w for w in report["warnings"]))

    def test_assistant_instructions_with_values_the_book_lacks_fail(self):
        llms = "# Marca\n\n> Versão 2.2.0\n\nBotão: `--cor-botao` #B3303C sobre #1F6E43.\n\n- [Selo](logo/selo.svg)\n"
        with tempfile.TemporaryDirectory() as tmp:
            report = self._package_with_assistant_file(tmp, llms)
        self.assertEqual(report["verdict"], "PACKAGE_INVALID")
        joined = "\n".join(report["failures"])
        self.assertIn("the book does not state", joined)
        for value in ("#B3303C", "--cor-botao", "2.2.0"):
            self.assertIn(value, joined)
        self.assertNotIn("#1F6E43", joined)
        self.assertIn("logo/selo.svg", joined)

    def test_projection_reads_values_not_lookalikes(self):
        llms = ("# Marca\n\nUse verde --nunca vermelho-- no fundo. <!--nota--> Veja #decadent.\n\n"
                "- [Guia](https://example.org/guia#abcdef)\n- [Logo](index.html#facade)\n"
                "- [Com espaço](<foto/prato 2x.jpg>)\n- [Ref][m]\n\n[m]: logo/marca.svg\n")
        with tempfile.TemporaryDirectory() as tmp:
            report = self._package_with_assistant_file(tmp, llms)
        self.assertEqual(report["verdict"], "PACKAGE_VALID", report["failures"])

    def test_projection_ignores_link_targets_commands_and_footnotes(self):
        llms = ("# Marca\n\nRode `npm install --save-dev`. Nota[^1].\n\n- [Topo](#facade)\n"
                "- [Busca](https://e.org/g?#abcdef)\n- [Wiki](https://e.org/wiki/Foo_(bar)#decade)\n"
                "- [Modelo](https://[seu-dominio]/marca)\n- Exemplo: `![Marca](caminho/arquivo.svg)`\n\n"
                "[^1]: Nota de rodapé.\n[Nota]: use sempre a marca.\n")
        with tempfile.TemporaryDirectory() as tmp:
            report = self._package_with_assistant_file(tmp, llms)
        self.assertEqual(report["verdict"], "PACKAGE_VALID", report["failures"])

    def test_projection_sees_colours_next_to_punctuation(self):
        for line in ("Cores: #1F6E43/#B3303C", "Gradiente #1F6E43-#B3303C", "_#B3303C_", "cor.#B3303C"):
            with tempfile.TemporaryDirectory() as tmp:
                report = self._package_with_assistant_file(tmp, f"# Marca\n\n{line}\n")
            self.assertIn("#B3303C", "\n".join(report["failures"]), line)

    def test_projection_edge_forms_are_read(self):
        cases = {
            "Versão 2026.12.1": "2026.12.1",
            '[Selo][s]\n\n[s]: logo/selo.svg "Selo"': "logo/selo.svg",
            "```css\n:root { --cor-nova: red; }\n": "--cor-nova",
            "Abra com `<!--` no HTML. Use #B3303C. Feche com `-->`.": "#B3303C",
        }
        for body, expected in cases.items():
            with tempfile.TemporaryDirectory() as tmp:
                report = self._package_with_assistant_file(tmp, f"# Marca\n\n{body}\n")
            self.assertIn(expected, "\n".join(report["failures"]), body)

    def test_unusable_link_targets_are_unresolved_not_a_crash(self):
        llms = "# Marca\n\n- [a](x%00.svg)\n- [b](" + "x" * 300 + ")\n"
        with tempfile.TemporaryDirectory() as tmp:
            report = self._package_with_assistant_file(tmp, llms)
        self.assertIn("unresolved references (2)", "\n".join(report["failures"]))

    def test_projection_reads_variables_in_css_fences(self):
        llms = "# Marca\n\n```css\n:root { --cor-fundo: #1F6E43; --cor-nova: #1F6E43; }\n```\n"
        with tempfile.TemporaryDirectory() as tmp:
            report = self._package_with_assistant_file(tmp, llms)
        joined = "\n".join(report["failures"])
        self.assertIn("--cor-nova", joined)
        self.assertNotIn("--cor-fundo", joined)

    def test_unclosed_style_at_end_of_file_is_read_as_before(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp))
            html = (Path(tmp) / "index.html").read_text().replace("@media print", "@media screen")
            (Path(tmp) / "index.html").write_text(html + "<style>@media print{}")
            report = book_checks.inspect_folder(tmp)
        self.assertTrue(any("print stylesheet" in f for f in report["failures"]))

    def test_projection_reference_links_and_dotted_numbers_are_checked(self):
        llms = "# Marca\n\nPublicado em 19.12.26. Use `var(--cor-outra)`.\n\n[Selo][s]\n\n[s]: logo/selo.svg\n"
        with tempfile.TemporaryDirectory() as tmp:
            report = self._package_with_assistant_file(tmp, llms)
        joined = "\n".join(report["failures"])
        for value in ("19.12.26", "--cor-outra", "logo/selo.svg"):
            self.assertIn(value, joined)

    def test_linked_licence_text_is_not_a_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp), extra='<a href="OFL.txt">Licença da fonte</a>')
            (Path(tmp) / "OFL.txt").write_text("Version 1.1.0 of the licence. Run with `--help`. #ABCDEF\n")
            report = book_checks.inspect_folder(tmp)
        self.assertEqual(report["verdict"], "PACKAGE_VALID", report["failures"])

    def test_unreadable_contract_is_a_failure_not_a_crash(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            write_package(Path(tmp))
            contract = Path(outside) / "brand-spec.json"
            contract.write_bytes(b'{"a":"\xff"}')
            report = book_checks.inspect_folder(tmp, contract)
            self.assertEqual(book_checks.main(["book_checks.py", str(Path(outside) / "nowhere"), "--text"]), 1)
        self.assertTrue(any("contract not readable" in f for f in report["failures"]))

    def test_contract_colours_the_book_never_states_warn(self):
        spec = {"meta": {"schema_version": 5}, "visual": {"tokens": {"color": {
            "green": {"$type": "color", "$value": "#1F6E43", "name": "Verde Rede"},
            "red": {"$type": "color", "$value": "#B3303C", "name": "Vermelho"}}}}}
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            write_package(Path(tmp), extra="<p>Use Verde Rede #1F6E43.</p>")
            contract = Path(outside) / "brand-spec.json"
            contract.write_text(json.dumps(spec))
            report = book_checks.inspect_folder(tmp, contract)
        self.assertEqual(report["verdict"], "PACKAGE_VALID", report["failures"])
        found = [w for w in report["warnings"] if "contract colours" in w]
        self.assertEqual(len(found), 1, report["warnings"])
        self.assertIn("#B3303C", found[0])
        self.assertNotIn("#1F6E43", found[0])

    def test_report_template_ships_with_the_runtime(self):
        template = (ROOT / "templates" / "brand-report.template.md").read_text()
        for heading in ("## Stages", "## Direction criteria", "## Pending", "## Touchpoints", "## Who judged"):
            self.assertIn(heading, template)

    def test_missing_print_stylesheet_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_package(Path(tmp))
            html = (Path(tmp) / "index.html").read_text().replace("@media print", "@media screen")
            (Path(tmp) / "index.html").write_text(html)
            report = book_checks.inspect_folder(tmp)
        self.assertTrue(any("print stylesheet" in f for f in report["failures"]))

    def test_raster_content_blocks_svg_master(self):
        svg = '<svg xmlns="http://www.w3.org/2000/svg"><image href="data:image/png;base64,AAAA"/></svg>'
        with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as handle:
            handle.write(svg)
            path = handle.name
        try:
            self.assertEqual(asset_checks.inspect_svg(path)["verdict"], "SVG_STRUCTURE_INVALID")
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
