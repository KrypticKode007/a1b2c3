from core.code_healer import CodeHealerEngine

def test_m21_code_healer_fixes_tabs_and_blocks_broken_syntax(tmp_path):
    healer = CodeHealerEngine(repo_root=str(tmp_path))

    # 1. Mixed tab/space indentation + CRLF gets healed cleanly
    messy_code = "def greet():\r\n\treturn 'hello'   \r\n"
    res = healer.validate_and_heal_text(messy_code, filename="messy.py")
    assert res["valid"] is True
    assert res["changed"] is True
    assert "\t" not in res["healed_source"]
    assert "\r" not in res["healed_source"]

    # 2. Unclosed parenthesis / broken block is rejected BEFORE touching disk
    broken_code = "def broken():\n    x = (1 + 2\n    return x\n"
    bad_file = tmp_path / "broken.py"
    write_res = healer.safe_write_python(str(bad_file), broken_code)
    assert write_res["written"] is False
    assert not bad_file.exists()

    # 3. Valid code writes cleanly
    good_file = tmp_path / "good.py"
    ok_res = healer.safe_write_python(str(good_file), messy_code)
    assert ok_res["written"] is True
    assert good_file.is_file()
