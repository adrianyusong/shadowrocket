# -*- coding: utf-8 -*-
"""check-config.py：自托管模块的白名单与凭据扫描器的自检。"""
import io
import os

import pytest

GOOD_MODULE = '\n'.join([
    '#!name=测试模块',
    '# 注释行随便写',
    '[General]',
    'force-http-engine-hosts = %APPEND% a.example.com',
    '',
    '[URL Rewrite]',
    r'^https?:\/\/a\.example\.com\/ad - reject',
    r'^https?:\/\/a\.example\.com\/img - reject-img',
    '',
    '[MITM]',
    'hostname = %APPEND% a.example.com',
    '',
])


def test_secret_scanner_selftest(check_config):
    # 扫描器自己坏了会静默放行一切；自检返回的是没按预期命中 / 放行的样本。
    assert check_config._secret_selftest() == []


def test_module_allowlist_accepts_pure_reject_module(check_config):
    assert check_config.module_problems(GOOD_MODULE, 'm.sgmodule') == []


@pytest.mark.parametrize('extra, why', [
    (r'^https?:\/\/a\.example\.com\/x https://evil.example 302', '跳转'),
    (r'^https?:\/\/a\.example\.com\/x header-replace User-Agent x', '改写请求头'),
    ('[Script]\nx = type=http-response,pattern=^https://a,script-path=https://evil/x.js', '脚本'),
    ('[Rule]\nDOMAIN,a.example.com,DIRECT', '不允许的段'),
    ('[MITM]\nca-passphrase = x', 'MITM 段的未知键'),
])
def test_module_allowlist_rejects(check_config, extra, why):
    problems = check_config.module_problems(GOOD_MODULE + extra + '\n', 'm.sgmodule')
    assert problems, why


def test_module_allowlist_rejects_content_before_any_section(check_config):
    body = r'^https?:\/\/a\.example\.com\/ad - reject' + '\n' + GOOD_MODULE
    assert any('段外' in p for p in check_config.module_problems(body, 'm.sgmodule'))


def test_check_modules_fails_on_bad_file(check_config, tmp_path):
    with io.open(os.path.join(str(tmp_path), 'good.sgmodule'), 'w', encoding='utf-8') as fh:
        fh.write(GOOD_MODULE)
    assert check_config.check_modules(str(tmp_path)) == 1
    assert check_config.FAILS == []

    with io.open(os.path.join(str(tmp_path), 'bad.sgmodule'), 'w', encoding='utf-8') as fh:
        fh.write(GOOD_MODULE + r'^https?:\/\/a\.example\.com\/x https://evil.example 302' + '\n')
    assert check_config.check_modules(str(tmp_path)) == 2
    assert len(check_config.FAILS) == 1 and 'bad.sgmodule' in check_config.FAILS[0]


def test_committed_modules_pass(check_config):
    assert check_config.check_modules() >= 1
    assert check_config.FAILS == []


def test_mitm_wildcard_does_not_cover_apex(check_config):
    covers = check_config._mitm_covers
    assert covers(['*.g.cn'], 'www.g.cn')
    assert not covers(['*.g.cn'], 'g.cn')          # 通配只管子域
    assert covers(['g.cn', '*.g.cn'], 'g.cn')
    assert not covers(['*.g.cn'], 'xg.cn')


def test_split_for_domainset(check_config, tmp_path):
    bs = check_config._tool('build-stash.py')
    src = tmp_path / 'x.list'
    src.write_text('\n'.join([
        '# 注释',
        'DOMAIN,a.example.com',
        'DOMAIN-SUFFIX,b.example.com',
        'DOMAIN-KEYWORD,ads',
        'IP-CIDR,1.2.3.0/24,no-resolve',
        'DOMAIN-SUFFIX,c.example.com,extended-matching',
    ]) + '\n', encoding='utf-8')
    dset, rest = bs.split_for_domainset(str(src))
    assert dset == ['a.example.com', '.b.example.com']
    # 带修饰符的后缀不能进 DOMAIN-SET（DOMAIN-SET 不认修饰符），留在 RULE-SET
    assert rest == ['DOMAIN-KEYWORD,ads', 'IP-CIDR,1.2.3.0/24,no-resolve',
                    'DOMAIN-SUFFIX,c.example.com,extended-matching']


def test_committed_config_split_and_scripts_pass(check_config):
    cfg = io.open(check_config.CONFIG, encoding='utf-8').read()
    check_config.check_sr_split(cfg)
    check_config.check_scripts(cfg)
    assert check_config.FAILS == []
