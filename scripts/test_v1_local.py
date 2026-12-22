"""Run only against the disposable PostgreSQL container on localhost:55439/phase1.
Never reads .env; external Python socket connections are blocked.
"""
import os, sys, socket
sys.path.insert(0, os.getcwd())
for key in list(os.environ):
    if key.startswith('APP_'): del os.environ[key]
os.environ.update(APP_ENVIRONMENT='test', APP_DATABASE_URL='postgresql+psycopg://postgres:disposable@127.0.0.1:55439/phase1', APP_DEVELOPMENT_AUTH_TOKEN='test-admin-token', APP_DEVELOPMENT_ADVISOR_TOKEN='test-advisor-token', APP_LOCAL_INSECURE_COOKIE='true')
import pydantic_settings.sources.providers.dotenv as dotenv
dotenv.DotEnvSettingsSource.__call__ = lambda self: {}
def blocked(*a, **k): raise RuntimeError('External network disabled')
socket.socket.connect = blocked
import pytest
raise SystemExit(pytest.main(['-p', 'no:cacheprovider', *sys.argv[1:]]))
