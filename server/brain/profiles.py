"""Loader hồ sơ v1 theo L-08; không gọi mạng hoặc tự đổi hồ sơ đang dùng."""
from dataclasses import dataclass
from pathlib import Path
import tomllib
from types import MappingProxyType
from typing import Mapping


class ProfileError(ValueError):
    pass


@dataclass(frozen=True)
class Profile:
    id: str
    name: str
    system_prompt: str
    initial_prompt: str  # Chỉ truyền tới VoiceSession.set_stt_prompt.


@dataclass(frozen=True)
class ProfileCatalog:
    default_profile: str
    profiles: Mapping[str, Profile]

    def get(self, profile_id: str | None = None) -> Profile:
        key = self.default_profile if profile_id is None else profile_id
        try:
            return self.profiles[key]
        except (KeyError, TypeError):
            raise ProfileError("Hồ sơ không tồn tại; giữ nguyên hồ sơ đang dùng") from None


def load_profiles(directory: Path) -> ProfileCatalog:
    try:
        root = directory.resolve(strict=True)
    except OSError:
        raise ProfileError("Không tìm thấy thư mục hồ sơ") from None

    def read(relative, limit):
        if not isinstance(relative, str) or not relative or Path(relative).is_absolute() or ".." in Path(relative).parts:
            raise ProfileError("Đường dẫn hồ sơ không hợp lệ")
        file = (root / relative).resolve(strict=True)
        if not file.is_relative_to(root) or not file.is_file():
            raise ProfileError("Tệp hồ sơ nằm ngoài thư mục")
        with file.open("rb") as source:
            data = source.read(limit + 1)
        if len(data) > limit:
            raise ProfileError("Tệp hồ sơ vượt giới hạn")
        return data.decode("utf-8")

    try:
        data = tomllib.loads(read("manifest.toml", 16_384))
        if type(data.get("version")) is not int or data["version"] != 1:
            raise ProfileError("Phiên bản hồ sơ không hỗ trợ")
        if set(data["profiles"]) != {"code", "nestwidget", "viet-tai-lieu", "chung"}:
            raise ProfileError("Danh sách hồ sơ v1 không hợp lệ")
        if data["default_profile"] not in data["profiles"]:
            raise ProfileError("Thiếu hồ sơ mặc định")
        shared = read(data["shared_system_prompt"], 2400).strip()
        if not shared:
            raise ProfileError("Prompt chung rỗng")
        profiles = {}
        for key, entry in data["profiles"].items():
            name, initial = entry["name"], entry["initial_prompt"]
            if not isinstance(name, str) or not name.strip() or not isinstance(initial, str) or not initial.strip():
                raise ProfileError("Tên hồ sơ hoặc gợi ý Whisper rỗng")
            if len(initial.encode("utf-8")) > 300:
                raise ProfileError("Gợi ý Whisper vượt 300 byte")
            private = read(entry["system_prompt"], 2400).strip()
            system = shared + "\n\n" + private
            if not private or len(system.encode("utf-8")) > 2400:
                raise ProfileError("Prompt ghép rỗng hoặc vượt 2400 byte")
            profiles[key] = Profile(key, name, system, initial)
        return ProfileCatalog(data["default_profile"], MappingProxyType(profiles))
    except ProfileError:
        raise
    except (OSError, UnicodeError, ValueError, KeyError, TypeError):
        raise ProfileError("Không nạp được cấu hình hồ sơ v1") from None
