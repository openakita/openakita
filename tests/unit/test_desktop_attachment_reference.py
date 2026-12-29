import base64
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from PIL import Image

from openakita.agent.core import Agent
from openakita.api.routes import upload
from openakita.api.schemas import AttachmentInfo
from openakita.api.working_directories import resolve_chat_attachments
from openakita.core.intent_analyzer import _make_default
from openakita.runtime.desktop.attachments import (
    INLINE_IMAGE_MAX_BYTES,
    format_desktop_attachment_reference,
    format_vision_unavailable_notice,
    has_pending_media_or_attachments,
)
from openakita.sessions import Session


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["valid", "oversized", "missing", "outside", "no_vision"])
async def test_working_directory_image_routing(tmp_path, case):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    image_path = workspace / "diagram.png"
    Image.new("RGB", (2, 2), "blue").save(image_path)
    session = Session.create("desktop", "vision", "desktop_user", working_directory=str(workspace))
    attachment = AttachmentInfo(
        type="image",
        name=image_path.name,
        source="working_directory",
        relativePath=image_path.name,
        mime_type="image/png",
    )
    resolve_chat_attachments([attachment], session)
    assert attachment.local_path == str(image_path)
    assert attachment.url is None

    if case == "oversized":
        with image_path.open("r+b") as image_file:
            image_file.truncate(INLINE_IMAGE_MAX_BYTES + 1)
    elif case == "missing":
        image_path.unlink()
    elif case == "outside":
        outside_path = tmp_path / "outside.png"
        image_path.rename(outside_path)
        attachment.local_path = str(outside_path)

    prompt = "Describe the image."
    agent = SimpleNamespace(
        memory_manager=Mock(store=None),
        agent_state=SimpleNamespace(),
        brain=SimpleNamespace(
            _llm_client=SimpleNamespace(
                has_any_endpoint_with_capability=lambda capability: (
                    capability == "vision" and case != "no_vision"
                ),
            ),
            get_fallback_model=lambda _: None,
            model="vision-model",
        ),
        _intent_analyzer=SimpleNamespace(analyze=AsyncMock(return_value=_make_default(prompt))),
        _tools=[],
        _effective_tools=[],
        _configure_knowledge_priority_turn=Mock(),
        _resolve_intent_schema_promotions=Mock(return_value=[]),
        _resolve_memory_workspace_id=Mock(return_value="default"),
        _record_inbound_attachments=Mock(),
        _build_system_prompt_compiled=AsyncMock(return_value=""),
        _compress_context_for_prepare=AsyncMock(side_effect=lambda messages, **kwargs: messages),
        _dispatch_agent_run_start=AsyncMock(return_value=[]),
    )
    messages, *_ = await Agent._prepare_session_context(
        agent, prompt, [], session.id, session, None, "vision", attachments=[attachment], mode="ask"
    )

    content = messages[-1]["content"]
    image_blocks = [part for part in content if part["type"] == "image_url"]
    if case == "valid":
        expected = base64.b64encode(image_path.read_bytes()).decode("ascii")
        assert image_blocks == [
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{expected}"}}
        ]
        assert attachment.url is None
    else:
        assert image_blocks == []
        notice = content[-1]["text"]
        assert image_path.name in notice
        if case == "no_vision":
            assert str(image_path) in notice
        else:
            assert "体积过大或读取失败" in notice


def test_non_media_data_uri_attachment_is_saved_not_inlined(monkeypatch, tmp_path):
    monkeypatch.setattr(upload, "UPLOAD_DIR", tmp_path)
    raw = b"hello,xlsx"
    encoded = base64.b64encode(raw).decode("ascii")

    text = format_desktop_attachment_reference(
        att_type="document",
        att_name="report.xlsx",
        att_mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        att_url=f"data:application/octet-stream;base64,{encoded}",
    )

    saved_files = list(tmp_path.iterdir())
    assert len(saved_files) == 1
    assert saved_files[0].read_bytes() == raw
    assert "data:application/octet-stream;base64" not in text
    assert encoded not in text
    assert "/api/uploads/" in text
    assert str(saved_files[0]) in text


def test_uploaded_attachment_url_is_kept_as_short_reference():
    text = format_desktop_attachment_reference(
        att_type="document",
        att_name="report.xlsx",
        att_mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        att_url="/api/uploads/123_report.xlsx",
    )

    assert text == (
        "[文档: report.xlsx "
        "(application/vnd.openxmlformats-officedocument.spreadsheetml.sheet)] "
        "URL: /api/uploads/123_report.xlsx"
    )


def test_vision_unavailable_notice_tells_model_not_to_guess_image_content():
    text = format_vision_unavailable_notice(
        count=1,
        names=["hippo.png"],
        paths=["C:/tmp/hippo.png"],
    )

    assert "用户本轮发送了 1 张图片" in text
    assert "hippo.png" in text
    assert "当前所有可用 LLM 端点都没有 vision/图片理解能力" in text
    assert "无法查看、识别或描述图片内容" in text
    assert "不要猜测图片内容" in text
    assert "不要回答成自我介绍或闲聊" in text
    assert "OpenAkita 设置中心配置带 vision 能力" in text


def test_pending_media_or_attachments_are_detected():
    assert has_pending_media_or_attachments(attachments=[{"type": "image"}]) is True
    assert has_pending_media_or_attachments(pending_images=[{"local_path": "x.png"}]) is True
    assert has_pending_media_or_attachments() is False
