# @file test_uefi_variable_support.py
# Unit tests for UefiVariable Linux efivarfs support.
#
# Copyright (c) 2026, Zhaoqi Xu.
# SPDX-License-Identifier: BSD-2-Clause-Patent
"""Unit tests for edk2toollib.os.uefivariablesupport."""

import io
import logging
import os
import struct
from unittest.mock import patch

import pytest
from edk2toollib.os.uefivariablesupport import UefiVariable
from edk2toollib.uefi.uefi_multi_phase import (
    EFI_VARIABLE_BOOTSERVICE_ACCESS,
    EFI_VARIABLE_NON_VOLATILE,
    EFI_VARIABLE_RUNTIME_ACCESS,
    EFI_VARIABLE_TIME_BASED_AUTHENTICATED_WRITE_ACCESS,
)

EFI_GLOBAL_VARIABLE_GUID = "8be4df61-93ca-11d2-aa0d-00e098032b8c"


@pytest.mark.skipif(os.name == "nt", reason="Linux efivarfs test")
@pytest.mark.parametrize(
    "name,attrs",
    [
        ("BootOrder", EFI_VARIABLE_NON_VOLATILE | EFI_VARIABLE_BOOTSERVICE_ACCESS | EFI_VARIABLE_RUNTIME_ACCESS),
        ("SecureBoot", EFI_VARIABLE_BOOTSERVICE_ACCESS | EFI_VARIABLE_RUNTIME_ACCESS),
        (
            "PK",
            EFI_VARIABLE_NON_VOLATILE
            | EFI_VARIABLE_BOOTSERVICE_ACCESS
            | EFI_VARIABLE_RUNTIME_ACCESS
            | EFI_VARIABLE_TIME_BASED_AUTHENTICATED_WRITE_ACCESS,
        ),
        (
            "KEK",
            EFI_VARIABLE_NON_VOLATILE
            | EFI_VARIABLE_BOOTSERVICE_ACCESS
            | EFI_VARIABLE_RUNTIME_ACCESS
            | EFI_VARIABLE_TIME_BASED_AUTHENTICATED_WRITE_ACCESS,
        ),
    ],
)
def test_get_uefi_var_valid_runtime_attributes_no_error(caplog, name, attrs):
    """Reading runtime variables with valid UEFI attributes should not log an error."""
    payload = b"\x01\x02\x03\x04"
    raw = struct.pack("=I", attrs) + payload
    uefi_var = UefiVariable()

    with (
        caplog.at_level(logging.ERROR),
        patch("os.path.exists", return_value=True),
        patch("builtins.open", return_value=io.BytesIO(raw)),
    ):
        err, data = uefi_var.GetUefiVar(name, EFI_GLOBAL_VARIABLE_GUID)

    assert err == 0
    assert data == payload
    assert caplog.records == []


@pytest.mark.skipif(os.name == "nt", reason="Linux efivarfs test")
@pytest.mark.parametrize(
    "attrs",
    [
        0,
        EFI_VARIABLE_NON_VOLATILE | EFI_VARIABLE_BOOTSERVICE_ACCESS,
        EFI_VARIABLE_RUNTIME_ACCESS,
    ],
)
def test_get_uefi_var_missing_runtime_attributes_logs_error(caplog, attrs):
    """Reading a variable missing BOOTSERVICE_ACCESS or RUNTIME_ACCESS logs an error."""
    payload = b"\xaa\xbb"
    raw = struct.pack("=I", attrs) + payload
    uefi_var = UefiVariable()

    with (
        caplog.at_level(logging.ERROR),
        patch("os.path.exists", return_value=True),
        patch("builtins.open", return_value=io.BytesIO(raw)),
    ):
        err, data = uefi_var.GetUefiVar("TestVar", EFI_GLOBAL_VARIABLE_GUID)

    assert err == 0
    assert data == payload
    assert len(caplog.records) == 1
    assert f"Unexpected attributes value: {attrs}" in caplog.records[0].message
