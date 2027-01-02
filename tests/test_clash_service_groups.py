# -*- coding: utf-8 -*-
"""check-config.py：Clash 按服务测速组、订阅模板、sniffer 跳表与内嵌规则集的校验。"""
import io
import os
import re

import pytest

yaml = pytest.importorskip('yaml')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def clash_doc():
    with io.open(os.path.join(ROOT, 'config', 'clash.yaml'), encoding='utf-8') as fh:
        return yaml.safe_load(fh.read())


def _group(doc, name):
    return next(g for g in doc['proxy-groups'] if g['name'] == name)


def test_committed_clash_config_passes(check_config, clash_doc):
    bc = check_config._tool('build-clash.py')
    check_config.check_clash_service_groups(clash_doc, bc)
    check_config.check_clash_proxy_providers(clash_doc, bc)
    assert check_config.FAILS == []


def test_service_group_sits_right_before_its_region_group(check_config, clash_doc):
    bc = check_config._tool('build-clash.py')
    for name, base, _url, _status, sels in bc.SERVICE_CHECKS:
        for sel in sels:
            cands = _group(clash_doc, sel)['proxies']
            assert cands.index(name) == cands.index(base) - 1, (sel, name)


def test_filter_drift_fails(check_config, clash_doc):
    bc = check_config._tool('build-clash.py')
    _group(clash_doc, bc.SERVICE_CHECKS[0][0])['filter'] = '(?i)日本'
    check_config.check_clash_service_groups(clash_doc, bc)
    assert len(check_config.FAILS) == 1 and 'filter' in check_config.FAILS[0]


def test_http_test_url_fails(check_config, clash_doc):
    bc = check_config._tool('build-clash.py')
    name, _base, url, _status, _sels = bc.SERVICE_CHECKS[0]
    _group(clash_doc, name)['url'] = url.replace('https://', 'http://')
    check_config.check_clash_service_groups(clash_doc, bc)
    assert len(check_config.FAILS) == 1 and 'https' in check_config.FAILS[0]


def test_service_group_after_its_region_group_fails(check_config, clash_doc):
    bc = check_config._tool('build-clash.py')
    name, base, _url, _status, sels = bc.SERVICE_CHECKS[0]
    cands = _group(clash_doc, sels[0])['proxies']
    cands.remove(name)
    cands.insert(cands.index(base) + 1, name)
    check_config.check_clash_service_groups(clash_doc, bc)
    assert len(check_config.FAILS) == 1 and '前面' in check_config.FAILS[0]


def test_provider_without_long_timeout_fails(check_config, clash_doc):
    bc = check_config._tool('build-clash.py')
    del clash_doc['proxy-providers']['airport']['health-check']['timeout']
    check_config.check_clash_proxy_providers(clash_doc, bc)
    assert len(check_config.FAILS) == 1 and 'timeout' in check_config.FAILS[0]


def test_uncommented_optional_providers_pass(check_config):
    raw = io.open(os.path.join(ROOT, 'config', 'clash.yaml'), encoding='utf-8').read()
    section = raw.split('proxy-providers:', 1)[1].split('\nproxy-groups:', 1)[0]
    uncommented = []
    in_block = False
    for line in section.splitlines():
        if re.match(r'^  # (airport-b|cf):$', line):
            in_block = True
        elif in_block and line.strip() and not line.startswith('  #   '):
            in_block = False
        if in_block:
            if line.startswith('  #     # '):
                continue
            uncommented.append(re.sub(r'^  # ', '  ', line, count=1))
        else:
            uncommented.append(line)
    doc = yaml.safe_load('proxy-providers:\n' + '\n'.join(uncommented))
    provs = doc['proxy-providers']
    assert {'airport', 'airport-b', 'cf'} <= set(provs)
    bc = check_config._tool('build-clash.py')
    check_config.check_clash_proxy_providers(doc, bc)
    assert check_config.FAILS == []


def test_sniffer_skip_dst_tamper_fails(check_config, monkeypatch, tmp_path):
    raw = io.open(os.path.join(ROOT, 'config', 'clash.yaml'), encoding='utf-8').read()
    doc = yaml.safe_load(raw)
    doc['sniffer']['skip-dst-address'] = ['127.0.0.0/8']
    fake_conf = tmp_path / 'default.conf'
    fake_conf.write_text('', encoding='utf-8')
    fake_clash = tmp_path / 'clash.yaml'
    fake_clash.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding='utf-8')
    monkeypatch.setattr(check_config, 'CONFIG', str(fake_conf))
    check_config.check_clash()
    assert any('skip-dst-address' in f for f in check_config.FAILS)


def test_inline_direct_provider_required(check_config, monkeypatch, tmp_path):
    raw = io.open(os.path.join(ROOT, 'config', 'clash.yaml'), encoding='utf-8').read()
    doc = yaml.safe_load(raw)
    doc['rule-providers']['direct-ipcidr'] = {
        'type': 'http',
        'behavior': 'ipcidr',
        'format': 'mrs',
        'url': 'https://raw.githubusercontent.com/adrianyusong/shadowrocket/main/mrs/direct-ipcidr.mrs',
        'path': './ruleset/direct-ipcidr.mrs',
        'interval': 86400,
    }
    fake_conf = tmp_path / 'default.conf'
    fake_conf.write_text('', encoding='utf-8')
    fake_clash = tmp_path / 'clash.yaml'
    fake_clash.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding='utf-8')
    monkeypatch.setattr(check_config, 'CONFIG', str(fake_conf))
    check_config.check_clash()
    assert any('direct-ipcidr' in f and 'type: inline' in f for f in check_config.FAILS)


def test_inline_china_domains_provider_required(check_config, clash_doc, monkeypatch, tmp_path):
    assert clash_doc['rule-providers']['ChinaDomains-domain']['type'] == 'inline'
    doc = clash_doc
    doc['rule-providers']['ChinaDomains-domain'] = {
        'type': 'http',
        'behavior': 'domain',
        'format': 'mrs',
        'url': 'https://raw.githubusercontent.com/adrianyusong/shadowrocket/main/mrs/ChinaDomains-domain.mrs',
        'path': './ruleset/ChinaDomains-domain.mrs',
        'interval': 86400,
    }
    fake_conf = tmp_path / 'default.conf'
    fake_conf.write_text('', encoding='utf-8')
    fake_clash = tmp_path / 'clash.yaml'
    fake_clash.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding='utf-8')
    monkeypatch.setattr(check_config, 'CONFIG', str(fake_conf))
    check_config.check_clash()
    assert any('ChinaDomains-domain' in f and 'type: inline' in f for f in check_config.FAILS)


def test_dns_cache_algorithm_arc_required(check_config, clash_doc, monkeypatch, tmp_path):
    assert clash_doc['dns']['cache-algorithm'] == 'arc'
    clash_doc['dns']['cache-algorithm'] = 'lru'
    fake_conf = tmp_path / 'default.conf'
    fake_conf.write_text('', encoding='utf-8')
    fake_clash = tmp_path / 'clash.yaml'
    fake_clash.write_text(yaml.safe_dump(clash_doc, allow_unicode=True, sort_keys=False), encoding='utf-8')
    monkeypatch.setattr(check_config, 'CONFIG', str(fake_conf))
    check_config.check_clash()
    assert any('cache-algorithm' in f for f in check_config.FAILS)


def test_provider_interval_drift_fails(check_config, clash_doc):
    bc = check_config._tool('build-clash.py')
    assert clash_doc['proxy-providers']['airport']['interval'] == bc.PROVIDER_INTERVAL
    clash_doc['proxy-providers']['airport']['interval'] = 3600
    check_config.check_clash_proxy_providers(clash_doc, bc)
    assert len(check_config.FAILS) == 1 and 'interval' in check_config.FAILS[0]


def test_fake_ip_filter_includes_apns_and_banks(check_config, clash_doc):
    filt = set(clash_doc['dns']['fake-ip-filter'])
    expected = {
        '+.push.apple.com',
        '+.ccb.com', '+.abchina.com.cn', '+.psbc.com',
        '+.icbc.com.cn', '+.icbc.com', '+.boc.cn', '+.cmbchina.com',
    }
    assert expected <= filt
    cfg = io.open(check_config.CONFIG, encoding='utf-8').read()
    check_config.check_fakeip(cfg)
    check_config.check_realip_parity(cfg)
    assert check_config.FAILS == []


def test_orphan_clash_group_fails(check_config, clash_doc, monkeypatch, tmp_path):
    clash_doc['proxy-groups'].append({
        'name': '🧪 孤儿测试组',
        'type': 'select',
        'proxies': ['DIRECT'],
    })
    fake_conf = tmp_path / 'default.conf'
    fake_conf.write_text('', encoding='utf-8')
    fake_clash = tmp_path / 'clash.yaml'
    fake_clash.write_text(yaml.safe_dump(clash_doc, allow_unicode=True, sort_keys=False), encoding='utf-8')
    monkeypatch.setattr(check_config, 'CONFIG', str(fake_conf))
    check_config.check_clash()
    assert len(check_config.FAILS) == 1
    assert '孤儿策略组' in check_config.FAILS[0] and '🧪 孤儿测试组' in check_config.FAILS[0]


def test_orphan_clash_rule_provider_fails(check_config, clash_doc, monkeypatch, tmp_path):
    clash_doc['rules'] = [r for r in clash_doc['rules'] if 'RULE-SET,youtube-domain,' not in str(r)]
    clash_doc['sub-rules']['QUIC'] = [
        r for r in clash_doc['sub-rules']['QUIC'] if 'RULE-SET,youtube-domain,' not in str(r)
    ]
    fake_conf = tmp_path / 'default.conf'
    fake_conf.write_text('', encoding='utf-8')
    fake_clash = tmp_path / 'clash.yaml'
    fake_clash.write_text(yaml.safe_dump(clash_doc, allow_unicode=True, sort_keys=False), encoding='utf-8')
    monkeypatch.setattr(check_config, 'CONFIG', str(fake_conf))
    check_config.check_clash()
    assert len(check_config.FAILS) == 1
    assert '孤儿 rule-provider' in check_config.FAILS[0] and 'youtube-domain' in check_config.FAILS[0]


def test_orphan_stash_rule_provider_fails(check_config, monkeypatch, tmp_path):
    raw = io.open(os.path.join(ROOT, 'config', 'stash.stoverride'), encoding='utf-8').read()
    doc = yaml.safe_load(raw.replace('#!replace', ''))
    doc['rules'] = [r for r in doc['rules'] if 'RULE-SET,youtube-domain,' not in str(r)]
    fake_stash = tmp_path / 'stash.stoverride'
    fake_stash.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding='utf-8')
    monkeypatch.setattr(check_config, 'STASH_OVERRIDE', str(fake_stash))
    check_config.check_stash()
    assert len(check_config.FAILS) == 1
    assert 'Stash 孤儿 rule-provider' in check_config.FAILS[0] and 'youtube-domain' in check_config.FAILS[0]
