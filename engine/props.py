# SPDX-License-Identifier: GPL-3.0-or-later   Copyright 2026 0Code
# the prop library (30 things for a desert village), all built in code
from props_out import ALL as _A
from props_in import ALL as _B
ALL={**_A,**_B}; ALL.pop('calendar_frame',None); globals().update(ALL)
