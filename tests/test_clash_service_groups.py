# -*- coding: utf-8 -*-
"""check-config.py：Clash 独有的按服务测速组（build-clash.py 的 SERVICE_CHECKS）与订阅测速时限。

这几组只换测速地址、节点照抄地区直连组。filter 漂移、测速地址退回 http、在 select 组里
排到地区直连组后面、订阅的测速时限丢失，都不会让内核报错，只会让分组悄悄选错节点，
所以逐项各造一次。
"""
import io
import os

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
