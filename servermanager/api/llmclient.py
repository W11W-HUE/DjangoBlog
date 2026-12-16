import logging
import os

from openai import OpenAI, APITimeoutError

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = 'https://api.openai.com/v1'
DEFAULT_MODEL = 'gpt-4o-mini'


class LLMError(Exception):
    """上游调用失败（超时、鉴权、限流等统一收口）"""


class LLMTimeout(LLMError):
    """上游超时"""


class LLMClient:
    """按 OpenAI 兼容协议调用大模型；密钥只从环境变量读取"""

    def __init__(self, base_url=None, model=None, timeout=30, api_key=None):
        self.base_url = base_url or os.environ.get(
            'LLM_BASE_URL') or DEFAULT_BASE_URL
        self.model = model or os.environ.get('LLM_MODEL') or DEFAULT_MODEL
        self.timeout = timeout or 30
        self.api_key = api_key or os.environ.get('OPENAI_API_KEY', '')

    @property
    def configured(self):
        return bool(self.api_key)

    def _client(self):
        return OpenAI(api_key=self.api_key, base_url=self.base_url,
                      timeout=self.timeout)

    def chat(self, prompt, max_tokens=800):
        """非流式：返回完整文本"""
        try:
            resp = self._client().chat.completions.create(
                model=self.model,
                messages=[{'role': 'user', 'content': prompt}],
                max_tokens=max_tokens,
                temperature=0.3,
            )
            return resp.choices[0].message.content or ''
        except APITimeoutError as e:
            logger.error('LLM timeout')
            raise LLMTimeout('上游超时') from e
        except Exception as e:
            logger.error('LLM call failed: %s', type(e).__name__)
            raise LLMError('上游调用失败') from e

    def stream_chat(self, prompt, max_tokens=800):
        """流式：逐段 yield 文本"""
        try:
            stream = self._client().chat.completions.create(
                model=self.model,
                messages=[{'role': 'user', 'content': prompt}],
                max_tokens=max_tokens,
                temperature=0.3,
                stream=True,
            )
            for chunk in stream:
                if not chunk.choices:
                    continue
                text = getattr(chunk.choices[0].delta, 'content', None)
                if text:
                    yield text
        except APITimeoutError as e:
            logger.error('LLM timeout')
            raise LLMTimeout('上游超时') from e
        except Exception as e:
            logger.error('LLM stream failed: %s', type(e).__name__)
            raise LLMError('上游调用失败') from e
