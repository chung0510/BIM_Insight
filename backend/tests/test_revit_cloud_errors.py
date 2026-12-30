import io
import json
from urllib.error import HTTPError, URLError

import pytest
from fastapi import HTTPException

import app.revit_cloud as cloud


def client():
    return cloud.RevitCloud(cloud.RevitCloudConfig(url='https://theyqrzfubixcclnxlpl.supabase.co',secret_key='sb_secret_'+'a'*40))


def test_transient_read_error_retries_once(monkeypatch):
    calls=[]
    def open_request(*args,**kwargs):
        calls.append(1)
        if len(calls)==1:raise HTTPError('https://private.invalid',503,'unavailable',{},io.BytesIO(b'{}'))
        return io.BytesIO(b'{"items":[],"total":0}')
    monkeypatch.setattr(cloud,'urlopen',open_request)
    monkeypatch.setattr(cloud,'sleep',lambda _:None,raising=False)
    assert client().rpc('reviews_list',{'owner_key':'private-owner'})['total']==0
    assert len(calls)==2


@pytest.mark.parametrize('code,expected', [('PGRST202','revit_cloud_schema_missing'),('PGRST205','revit_cloud_schema_missing')])
def test_missing_rpc_has_specific_setup_error(monkeypatch,code,expected):
    def fail(*args,**kwargs):raise HTTPError('https://private.invalid',404,'not found',{},io.BytesIO(json.dumps({'code':code}).encode()))
    monkeypatch.setattr(cloud,'urlopen',fail)
    with pytest.raises(HTTPException) as result:client().rpc('reviews_list')
    assert result.value.detail==expected


def test_write_network_failure_is_not_automatically_repeated(monkeypatch):
    calls=[]
    def fail(*args,**kwargs):calls.append(1);raise URLError('private transport information')
    monkeypatch.setattr(cloud,'urlopen',fail)
    with pytest.raises(HTTPException) as result:client().rpc('review_put',{'record':{}})
    assert len(calls)==1
    assert result.value.detail=='revit_cloud_unavailable'
