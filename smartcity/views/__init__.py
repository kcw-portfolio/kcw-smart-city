from .auth import (
    LoginPageView,
    LogoutView,
)

from .dashboard import DashboardPageView

from .devices import (
    DeviceManagePageView,
    DeviceListCreateDeleteView,
    DeviceDetailUpdateDeleteView,
    SensorCreateDeleteView,
    SensorDetailUpdateDeleteView,
)

from .users import (
    UserManagePageView,
    UserListCreateDeleteView,
    UserDetailUpdateDeleteView,
    GroupListCreateDeleteView,
    GroupDetailUpdateDeleteView,
)

from .roles import (
    RoleManagePageView,
    RoleListCreateDeleteView,
    RoleDetailUpdateDeleteView,
    FunctionListCreateDeleteView,
    FunctionDetailUpdateDeleteView,
)

from .settings import SettingManagePageView, SettingUpdateView

from .events import (
    EventManagePageView,
    EventListCreateDeleteView,
    EventDetailUpdateDeleteView,
)

from .alerts import (
    AlertManagePageView,
    AlertRuleListCreateDeleteView,
    AlertRuleDetailUpdateDeleteView,
    AlertBroadcastInternalView,
)
