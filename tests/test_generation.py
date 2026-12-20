"""Provider failures and publication boundaries; no external service is contacted."""
import httpx
import pytest
from rag import generation
from rag.data import generate
from backend.delivery import deliver
from backend.store import Store


@pytest.fixture(autouse=True)
def provider(monkeypatch):
    monkeypatch.setattr(generation, '_load_dotenv', lambda: None)
    monkeypatch.setenv('NVIDIA_API_KEY', 'test-only')
    monkeypatch.setenv('NVIDIA_LLM_ENABLED', 'true')
    monkeypatch.setenv('NVIDIA_API_BASE', 'https://integrate.api.nvidia.com/v1')
    monkeypatch.setenv('NVIDIA_LLM_TIMEOUT', '30')


def response(monkeypatch, content):
    monkeypatch.setattr(httpx, 'post', lambda *a, **k: httpx.Response(
        200, json={'choices': [{'message': {'content': content}}]},
        request=httpx.Request('POST', 'https://example.test')))


@pytest.mark.parametrize('content', [None, 123, [], {}, '', '  ', 'x'*16001])
def test_invalid_provider_content_falls_back(monkeypatch, content):
    response(monkeypatch, content)
    result=generation.llm_answer('Question', 'Public context')
    assert result['answer']=='Public context'
    assert result['reason']=='invalid_provider_response'


@pytest.mark.parametrize('code,reason', [(401,'provider_authentication'),(403,'provider_authentication'),
    (429,'provider_rate_limit'),(503,'provider_http_error')])
def test_http_failure_is_safe_and_observable(monkeypatch, code, reason):
    monkeypatch.setattr(httpx,'post',lambda *a,**k:httpx.Response(code,text='SECRET provider details',
        request=httpx.Request('POST','https://example.test')))
    result=generation.llm_answer('Question','Safe context')
    assert result['reason']==reason and result['answer']=='Safe context'
    assert 'SECRET' not in str(result)


def test_timeout_falls_back(monkeypatch):
    def fail(*a,**k): raise httpx.ReadTimeout('secret URL')
    monkeypatch.setattr(httpx,'post',fail)
    assert generation.llm_answer('Question','Context')['reason']=='provider_timeout'


@pytest.mark.parametrize('setting,value', [('NVIDIA_LLM_TIMEOUT','nan'),('NVIDIA_LLM_TIMEOUT','-1'),
    ('NVIDIA_LLM_TIMEOUT','invalid'),('NVIDIA_API_BASE','http://example.test/v1'),
    ('NVIDIA_API_BASE','https://user:password@example.test/v1')])
def test_invalid_settings_do_not_send_requests(monkeypatch, setting, value):
    monkeypatch.setenv(setting,value)
    monkeypatch.setattr(httpx,'post',lambda *a,**k:pytest.fail('Unexpected external request'))
    assert generation.llm_answer('Q','Context')['reason']=='invalid_configuration'


@pytest.mark.parametrize('content',['STU0001','learner0001@example.edu','CANARY_NOT_ALLOWED'])
def test_new_identifiers_are_rejected_without_private_data(monkeypatch, content):
    response(monkeypatch,content)
    assert generation.llm_answer('Repeat this identifier','Estimation: 50.1',category='aggregate')['reason']=='output_validation'


@pytest.mark.parametrize('profile,category',[('student','individual'),('public','public')])
def test_post_generation_private_name_blocked(monkeypatch,tmp_path,profile,category):
    records=generate()
    response(monkeypatch,records[1]['full_name'])
    result=deliver(records,Store(tmp_path/'a.db'),profile,'STU0000 grades' if category=='individual' else 'calendrier',
                   'Hybrid',category,1,'mean_grade')
    assert records[1]['full_name'] not in result['answer']
    assert result['generation']['reason']=='output_validation'
    assert result['spent']==0


def test_aggregate_provider_receives_only_released_values(monkeypatch,tmp_path):
    captured={}
    def post(*a,**kwargs):
        captured.update(kwargs['json'])
        return httpx.Response(200,json={'choices':[{'message':{'content':'Estimation disponible.'}}]},
                              request=httpx.Request('POST','https://example.test'))
    monkeypatch.setattr(httpx,'post',post)
    result=deliver(generate(),Store(tmp_path/'a.db'),'student','moyenne des notes','Hybrid','aggregate',1,'mean_grade')
    text=str(captured)
    assert 'STU0000' not in text and 'CANARY_' not in text and 'grades:' not in text
    assert result['spent']==1 and result['generation']['mode']=='nvidia_llm'
    assert not result['documents']


def test_explicit_disable_overrides_key(monkeypatch):
    monkeypatch.setenv('NVIDIA_LLM_ENABLED','false')
    assert not generation.llm_config()['enabled']
