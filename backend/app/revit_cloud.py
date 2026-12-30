"""Private Revit persistence for a trusted server or an operator's development process."""
import json
import os
from pathlib import Path
import sys
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from app.settings import load_settings


class RevitCloudConfig(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    url:str=Field(pattern=r'^https://[a-z0-9]{20}\.supabase\.co$')
    secret_key:SecretStr=Field(min_length=32,max_length=4096)

    def private_values(self):
        return {'url':self.url,'secret_key':self.secret_key.get_secret_value()}


class RevitCloud:
    def __init__(self,config):self.config=config

    def rpc(self,operation,payload=None):
        key=self.config.secret_key.get_secret_value()
        headers={'apikey':key,'Content-Type':'application/json','Accept':'application/json'}
        if key.startswith('eyJ'):headers['Authorization']='Bearer '+key
        request=Request(self.config.url+'/rest/v1/rpc/bim_insight_revit65',
                        data=json.dumps({'operation':operation,'p':payload or {}},ensure_ascii=False,allow_nan=False).encode(),
                        headers=headers,method='POST')
        # Reads can recover from a dropped connection; never repeat writes implicitly.
        attempts=2 if operation in {'ping','review_get','reviews_list','grade_get','grades_latest','analyses_list'} else 1
        for attempt in range(attempts):
            try:
                with urlopen(request,timeout=30) as response:
                    data=response.read(24*1024*1024+1)
                if len(data)>24*1024*1024:raise HTTPException(503,'revit_cloud_response_too_large')
                return json.loads(data)
            except HTTPError as error:
                try:detail=json.loads(error.read(32768))
                except Exception:detail={}
                finally:error.close()
                code=detail.get('code') if isinstance(detail,dict) else None
                if code in {'40001','23505'}:raise HTTPException(409,'revit_grade_conflict') from None
                if code in {'22023','23514'}:raise HTTPException(422,'revit_record_invalid') from None
                if code in {'PGRST202','PGRST205','42883','42P01'}:raise HTTPException(503,'revit_cloud_schema_missing') from None
                if error.code in {401,403}:raise HTTPException(503,'revit_cloud_credentials_invalid') from None
                if error.code in {429,502,503,504} and attempt+1<attempts:
                    sleep(.25);continue
                raise HTTPException(503,'revit_cloud_unavailable') from None
            except (URLError,OSError) as error:
                if attempt+1<attempts:
                    sleep(.25);continue
                timeout=isinstance(error,TimeoutError) or isinstance(getattr(error,'reason',None),TimeoutError)
                raise HTTPException(503,'revit_cloud_timeout' if timeout else 'revit_cloud_unavailable') from None
            except (ValueError,TypeError):
                raise HTTPException(503,'revit_cloud_invalid_response') from None


def configured_revit_cloud(directory):
    # Packaged clients must use a trusted hosted API, never a privileged key on each laptop.
    if getattr(sys,'frozen',False):return None
    endpoint=os.getenv('BIM_SUPABASE_URL')
    key=os.getenv('BIM_SUPABASE_SECRET_KEY')
    if endpoint or key:
        config=RevitCloudConfig(url=endpoint or '',secret_key=key or '')
    else:
        values=load_settings(Path(directory),'revit_cloud')
        if not values:return None
        config=RevitCloudConfig(**values)
    return RevitCloud(config)
