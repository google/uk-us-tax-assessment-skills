#!/usr/bin/env python3
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Compatibility shim for absl when running in standard Python environments without absl-py."""

import argparse
import sys
from typing import Any, Callable, Dict, List, Optional, Tuple


class _FlagHolder:
  """Holds a single flag value and emulates absl.flags.FlagHolder."""

  def __init__(self, name: str, default: Any, flag_type: type, help_text: str = ""):
    self.name = name
    self.value = default
    self.default = default
    self.flag_type = flag_type
    self.help_text = help_text


class _FlagsModule:
  """Emulates absl.flags."""

  def __init__(self):
    self._registered_flags: Dict[str, _FlagHolder] = {}

  def DEFINE_string(self, name: str, default: Optional[str], help: str = "") -> _FlagHolder:
    holder = _FlagHolder(name, default, str, help)
    self._registered_flags[name] = holder
    return holder

  def DEFINE_float(self, name: str, default: Optional[float], help: str = "") -> _FlagHolder:
    holder = _FlagHolder(name, default, float, help)
    self._registered_flags[name] = holder
    return holder

  def DEFINE_integer(self, name: str, default: Optional[int], help: str = "") -> _FlagHolder:
    holder = _FlagHolder(name, default, int, help)
    self._registered_flags[name] = holder
    return holder

  def DEFINE_boolean(self, name: str, default: Optional[bool], help: str = "") -> _FlagHolder:
    holder = _FlagHolder(name, default, bool, help)
    self._registered_flags[name] = holder
    return holder

  DEFINE_bool = DEFINE_boolean

  def DEFINE_enum(self, name: str, default: Optional[str], enum_values: List[str], help: str = "") -> _FlagHolder:
    holder = _FlagHolder(name, default, str, help)
    self._registered_flags[name] = holder
    return holder

  @property
  def FLAGS(self):
    return self

  def __getattr__(self, name: str) -> Any:
    if name in self._registered_flags:
      return self._registered_flags[name].value
    raise AttributeError(f"No such flag: {name}")


class _AppModule:
  """Emulates absl.app."""

  def __init__(self, flags_module: _FlagsModule):
    self._flags = flags_module

  def run(self, main: Callable[[List[str]], None]):
    parser = argparse.ArgumentParser()
    for name, holder in self._flags._registered_flags.items():
      flag_name = f"--{name}"
      safe_help = holder.help_text.replace("%", "%%")
      if holder.flag_type == bool:
        parser.add_argument(flag_name, action="store_true" if not holder.default else "store_false", default=holder.default, help=safe_help)
      else:
        parser.add_argument(flag_name, type=holder.flag_type, default=holder.default, help=safe_help)

    args, argv = parser.parse_known_args()
    for name, holder in self._flags._registered_flags.items():
      val = getattr(args, name, holder.default)
      if val is not None:
        holder.value = val

    main([sys.argv[0]] + argv)


def patch_unittest():
  """Patches unittest.TestCase with absltest convenience assertions."""
  import unittest
  if not hasattr(unittest.TestCase, "assertLen"):
    def assertLen(self, obj, expected, msg=None):
      self.assertEqual(len(obj), expected, msg)
    unittest.TestCase.assertLen = assertLen

  if not hasattr(unittest.TestCase, "assertBetween"):
    def assertBetween(self, value, min_v, max_v, msg=None):
      self.assertTrue(min_v <= value <= max_v, msg or f"{value} not between {min_v} and {max_v}")
    unittest.TestCase.assertBetween = assertBetween

  if not hasattr(unittest.TestCase, "assertStartsWith"):
    def assertStartsWith(self, actual, expected, msg=None):
      self.assertTrue(actual.startswith(expected), msg or f"{actual} does not start with {expected}")
    unittest.TestCase.assertStartsWith = assertStartsWith

  if not hasattr(unittest.TestCase, "assertEndsWith"):
    def assertEndsWith(self, actual, expected, msg=None):
      self.assertTrue(actual.endswith(expected), msg or f"{actual} does not end with {expected}")
    unittest.TestCase.assertEndsWith = assertEndsWith


def get_absl():
  """Returns (app, flags) using absl if installed, or fallback shims if not."""
  try:
    from absl import app as _app
    from absl import flags as _flags
    return _app, _flags
  except ImportError:
    flags_shim = _FlagsModule()
    app_shim = _AppModule(flags_shim)
    return app_shim, flags_shim
