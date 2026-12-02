"""Data models for device probing, hardware profiling, advisories, and CLI responses."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class DeviceSummary:
    """Represents a device entry reported by `adb devices -l`."""

    serial: str
    state: str
    model: str = ""
    manufacturer: str = ""
    display_name: str = ""
    usb_transport: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class RootStatus:
    """Represents root access and environment hints on the connected device."""

    rooted: bool
    su_binary_found: bool
    root_type_hint: str
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class HardwareProfile:
    """Represents hardware, OS, partition, and launcher configuration of the device."""

    manufacturer: str
    brand: str
    model: str
    device: str
    android_version: str
    sdk_int: int
    build_id: str
    build_tags: str
    abi: str
    ram_total_mb: int
    ram_available_mb: int
    data_free_mb: int
    is_ab_partition: bool
    is_dynamic_partitions: bool
    has_oem_partition: bool
    launchers: list[str] = field(default_factory=list)
    market_name: str = ""
    device_name: str = ""
    display_name: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class ExecutionCapabilities:
    """Execution mode and allowed operations determined for the connected device."""

    mode: str
    allowed_actions: list[str]
    recommended_action: str
    can_modify_global_settings: bool
    can_clear_system_app_data: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class AdvisoryItem:
    """Actionable consideration or warning presented to the user before taking action."""

    level: str
    code: str
    title: str
    detail: str
    tradeoff: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class ProbeReport:
    """Aggregated probe result returned by `cli.py probe`."""

    connected: bool
    connection_state: str
    device: DeviceSummary | None
    root_status: RootStatus
    hardware_profile: HardwareProfile | None
    capabilities: ExecutionCapabilities
    advisories: list[AdvisoryItem] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "connected": self.connected,
            "connection_state": self.connection_state,
            "device": self.device.to_dict() if self.device else None,
            "root_status": self.root_status.to_dict(),
            "hardware_profile": self.hardware_profile.to_dict() if self.hardware_profile else None,
            "capabilities": self.capabilities.to_dict(),
            "advisories": [item.to_dict() for item in self.advisories],
        }
