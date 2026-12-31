from collections.abc import Iterator

import pytest

from kitsuyui.content_addr.hasher import (
    HASHER_REGISTRY,
    HasherProtocol,
    MD5Hasher,
    SHA256Hasher,
    factory,
    generate_hasher,
    register_hasher_factory,
)
from kitsuyui.content_addr.types import RawItem


def test_sha256_hasher() -> None:
    hasher = SHA256Hasher()
    assert hasher.output_size_bytes == 32  # 256 bits
    item = RawItem(b"Hello, World!")
    expected_hash_hex = (
        "dffd6021bb2bd5b0af676290809ec3a53191dd81c7f70a4b28688a362182986f"
    )
    computed_hash = hasher.compute_hash(item)
    assert computed_hash.hex() == expected_hash_hex
    assert len(computed_hash) == hasher.output_size_bytes


def test_md5_hasher() -> None:
    hasher = MD5Hasher()
    assert hasher.output_size_bytes == 16  # 128 bits
    item = RawItem(b"Hello, World!")
    expected_hash_hex = "65a8e27d8879283831b664bd8b7f0ad4"
    computed_hash = hasher.compute_hash(item)
    assert computed_hash.hex() == expected_hash_hex
    assert len(computed_hash) == hasher.output_size_bytes


@pytest.fixture
def restore_registry() -> Iterator[None]:
    snapshot = dict(HASHER_REGISTRY)
    yield
    HASHER_REGISTRY.clear()
    HASHER_REGISTRY.update(snapshot)


def test_builtin_factories_are_registered() -> None:
    assert factory("sha256").compute_hash(RawItem(b"x")) == (
        SHA256Hasher().compute_hash(RawItem(b"x"))
    )
    assert factory("md5").output_size_bytes == 16


@pytest.mark.usefixtures("restore_registry")
def test_register_hasher_factory_registers_and_passes_arguments() -> None:
    @register_hasher_factory("custom-sha1")
    def custom_factory(label: str = "default") -> HasherProtocol:
        hasher = generate_hasher("sha1")()
        hasher.label = label  # type: ignore[attr-defined]
        return hasher

    assert "custom-sha1" in HASHER_REGISTRY
    assert custom_factory.__name__ == "custom_factory"
    hasher = factory("custom-sha1", label="given")
    assert hasher.output_size_bytes == 20
    assert hasher.label == "given"  # type: ignore[attr-defined]


@pytest.mark.usefixtures("restore_registry")
def test_register_hasher_factory_rejects_duplicate_name() -> None:
    original = HASHER_REGISTRY["sha256"]

    with pytest.raises(ValueError, match="'sha256' is already registered"):

        @register_hasher_factory("sha256")
        def other_factory() -> HasherProtocol:
            return MD5Hasher()

    assert HASHER_REGISTRY["sha256"] is original


def test_factory_rejects_unknown_name() -> None:
    with pytest.raises(ValueError, match="'no-such-hasher' is not registered"):
        factory("no-such-hasher")
