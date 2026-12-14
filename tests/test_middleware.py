"""Tests for middleware.

Covers:
    - RegistrationMiddleware: auto-registers new users
    - LoggingMiddleware: logs incoming messages and callbacks
"""

import datetime
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aiogram.types import CallbackQuery, Chat, Message, User


class TestRegistrationMiddleware:
    """Tests for the RegistrationMiddleware class."""

    @pytest.mark.asyncio
    async def test_registers_new_user_on_message(self):
        """Verify a new user is created on first message."""
        from utils.middleware import RegistrationMiddleware

        message = Message(
            message_id=1,
            date=datetime.datetime.now(),
            chat=Chat(id=123, type="private"),
            from_user=User(id=123, is_bot=False, first_name="Test", username="newuser"),
            text="/start",
        )

        middleware = RegistrationMiddleware()
        mock_handler = AsyncMock()

        mock_db = AsyncMock()
        mock_db.__aenter__.return_value = mock_db
        mock_db.__aexit__.return_value = False

        with patch("utils.middleware.AsyncSessionLocal", return_value=mock_db):
            with patch(
                "utils.middleware.get_user_by_username",
                new=AsyncMock(return_value=None),
            ):
                with patch(
                    "utils.middleware.create_user", new=AsyncMock()
                ) as mock_create_user:
                    await middleware(mock_handler, message, {})

        mock_create_user.assert_awaited_once()
        assert mock_create_user.call_args.kwargs["username"] == "newuser"
        assert mock_create_user.call_args.kwargs["chat_id"] == 123
        mock_handler.assert_awaited_once_with(message, {})

    @pytest.mark.asyncio
    async def test_skips_registration_for_existing_user(self):
        """Verify existing user is not re-registered."""
        from utils.middleware import RegistrationMiddleware

        message = Message(
            message_id=1,
            date=datetime.datetime.now(),
            chat=Chat(id=123, type="private"),
            from_user=User(
                id=123, is_bot=False, first_name="Test", username="existinguser"
            ),
            text="/start",
        )

        existing_user = MagicMock()
        existing_user.chat_id = 123

        middleware = RegistrationMiddleware()
        mock_handler = AsyncMock()

        mock_db = AsyncMock()
        mock_db.__aenter__.return_value = mock_db
        mock_db.__aexit__.return_value = False

        with patch("utils.middleware.AsyncSessionLocal", return_value=mock_db):
            with patch(
                "utils.middleware.get_user_by_username",
                new=AsyncMock(return_value=existing_user),
            ):
                with patch(
                    "utils.middleware.create_user", new=AsyncMock()
                ) as mock_create_user:
                    await middleware(mock_handler, message, {})

        mock_create_user.assert_not_called()
        mock_handler.assert_awaited_once_with(message, {})

    @pytest.mark.asyncio
    async def test_updates_chat_id_on_change(self):
        """Verify chat_id is updated if it changed."""
        from utils.middleware import RegistrationMiddleware

        message = Message(
            message_id=1,
            date=datetime.datetime.now(),
            chat=Chat(id=456, type="private"),
            from_user=User(
                id=456, is_bot=False, first_name="Test", username="existinguser"
            ),
            text="/start",
        )

        existing_user = MagicMock()
        existing_user.chat_id = 123  # Old chat_id

        middleware = RegistrationMiddleware()
        mock_handler = AsyncMock()

        mock_db = AsyncMock()
        mock_db.__aenter__.return_value = mock_db
        mock_db.__aexit__.return_value = False

        with patch("utils.middleware.AsyncSessionLocal", return_value=mock_db):
            with patch(
                "utils.middleware.get_user_by_username",
                new=AsyncMock(return_value=existing_user),
            ):
                with patch(
                    "utils.middleware.create_user", new=AsyncMock()
                ) as mock_create_user:
                    await middleware(mock_handler, message, {})

        mock_create_user.assert_not_called()
        assert existing_user.chat_id == 456
        mock_db.commit.assert_awaited_once()
        mock_handler.assert_awaited_once_with(message, {})

    @pytest.mark.asyncio
    async def test_handles_message_without_username(self):
        """Verify middleware handles user without username gracefully."""
        from utils.middleware import RegistrationMiddleware

        message = Message(
            message_id=1,
            date=datetime.datetime.now(),
            chat=Chat(id=123, type="private"),
            from_user=User(id=123, is_bot=False, first_name="Test", username=None),
            text="/start",
        )

        middleware = RegistrationMiddleware()
        mock_handler = AsyncMock()

        mock_db = AsyncMock()
        mock_db.__aenter__.return_value = mock_db
        mock_db.__aexit__.return_value = False

        with patch("utils.middleware.AsyncSessionLocal", return_value=mock_db):
            with patch(
                "utils.middleware.get_user_by_username", new=AsyncMock()
            ) as mock_get:
                with patch(
                    "utils.middleware.create_user", new=AsyncMock()
                ) as mock_create:
                    await middleware(mock_handler, message, {})

        mock_get.assert_not_called()  # Should skip DB check
        mock_create.assert_not_called()
        mock_handler.assert_awaited_once_with(message, {})


class TestLoggingMiddleware:
    """Tests for the LoggingMiddleware class."""

    @pytest.mark.asyncio
    async def test_logs_message_event(self):
        """Verify logging middleware logs text messages."""
        from utils.middleware import LoggingMiddleware

        message = Message(
            message_id=1,
            date=datetime.datetime.now(),
            chat=Chat(id=123, type="private"),
            from_user=User(
                id=123, is_bot=False, first_name="Test", username="testuser"
            ),
            text="Hello bot",
        )

        middleware = LoggingMiddleware()
        mock_handler = AsyncMock()

        with patch("utils.middleware.logger") as mock_logger:
            await middleware(mock_handler, message, {})

        mock_logger.info.assert_called()
        mock_handler.assert_awaited_once_with(message, {})

    @pytest.mark.asyncio
    async def test_logs_callback_event(self):
        """Verify logging middleware logs callback queries."""
        from utils.middleware import LoggingMiddleware

        user = User(id=123, is_bot=False, first_name="Test", username="testuser")
        _ = Chat(id=123, type="private")
        callback = CallbackQuery(
            id="cb_123",
            from_user=user,
            chat_instance="inst_123",
            data="doc_poster_terminator1",
        )

        middleware = LoggingMiddleware()
        mock_handler = AsyncMock()

        with patch("utils.middleware.logger") as mock_logger:
            await middleware(mock_handler, callback, {})

        mock_logger.info.assert_called()
        mock_handler.assert_awaited_once_with(callback, {})

    @pytest.mark.asyncio
    async def test_logs_error_and_re_raises(self):
        """Verify logging middleware logs exceptions and re-raises."""
        from utils.middleware import LoggingMiddleware

        message = Message(
            message_id=1,
            date=datetime.datetime.now(),
            chat=Chat(id=123, type="private"),
            from_user=User(
                id=123, is_bot=False, first_name="Test", username="testuser"
            ),
            text="Hello",
        )

        middleware = LoggingMiddleware()
        mock_handler = AsyncMock(side_effect=ValueError("test error"))

        with patch("utils.middleware.logger") as mock_logger:
            with pytest.raises(ValueError, match="test error"):
                await middleware(mock_handler, message, {})

        mock_logger.error.assert_called_once()

    @pytest.mark.asyncio
    async def test_does_not_log_raw_message_text(self, caplog):
        """Verify raw user text is not written to logs (privacy).

        Only the fact that a text message arrived is logged; its content
        is redacted so personal data never hits the logs.
        """
        from utils.middleware import LoggingMiddleware

        message = Message(
            message_id=1,
            date=datetime.datetime.now(),
            chat=Chat(id=123, type="private"),
            from_user=User(
                id=123, is_bot=False, first_name="Test", username="testuser"
            ),
            text="Мой телефон +48 123 456 789, почта secret@example.com",
        )

        middleware = LoggingMiddleware()
        mock_handler = AsyncMock()

        with caplog.at_level(logging.INFO, logger="utils.middleware"):
            await middleware(mock_handler, message, {})

        mock_handler.assert_awaited_once_with(message, {})
        assert "[text redacted]" in caplog.text
        assert "Мой телефон" not in caplog.text
        assert "+48 123 456 789" not in caplog.text
        assert "secret@example.com" not in caplog.text
