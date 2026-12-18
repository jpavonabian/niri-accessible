#!/usr/bin/env python3

# This file is part of I38.

# I38 is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation,
# either version 3 of the License, or (at your option) any later version.

# I38 is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR
# PURPOSE. See the GNU General Public License for more details.

# You should have received a copy of the GNU General Public License along with I38. If not, see <https://www.gnu.org/licenses/>.

# Modified by Jesús Pavón Abián, December 2026:
#  - Removed the "network" group check and the polkit agent (PromptGuard) that
#    declined password requests. Authorization is left to the session's polkit agent.
#  - User-facing strings are translatable with gettext (domain "i38-network").

"""NetworkManager operations for the network panel; no private password store.

Copyright (C) 2026 I38 contributors
SPDX-License-Identifier: GPL-3.0-or-later
"""

from collections import namedtuple
import gettext
from pathlib import Path
import uuid

import gi

gi.require_version("NM", "1.0")
from gi.repository import Gio, GLib, GObject, NM

DOMAIN = "i38-network"
LOCALE_DIR = Path(__file__).resolve().parent / "locale"
_translation = gettext.translation(DOMAIN, LOCALE_DIR, fallback=True)
_ = _translation.gettext
ngettext = _translation.ngettext

if (NM.MAJOR_VERSION, NM.MINOR_VERSION) < (1, 30):
    raise ValueError(_("The network panel requires libnm 1.30 or newer."))


NM_NAME = "org.freedesktop.NetworkManager"
NM_PATH = "/org/freedesktop/NetworkManager"
SECRET_PATH = NM_PATH + "/SecretAgent"
SECRET_INTERFACE = NM_NAME + ".SecretAgent"
SECURITY_SETTING = "802-11-wireless-security"
NETWORK_CONTROL = NM.ClientPermission.NETWORK_CONTROL
MODIFY_SYSTEM = NM.ClientPermission.SETTINGS_MODIFY_SYSTEM
MODIFY_OWN = NM.ClientPermission.SETTINGS_MODIFY_OWN
ApFlags = getattr(NM, "80211ApFlags")
ApSecurityFlags = getattr(NM, "80211ApSecurityFlags")

# Connection states. network.py imports these constants to compare them.
STATE_CONNECTED = _("Connected")
STATE_DISCONNECTED = _("Disconnected")
STATE_CONNECTING = _("Connecting")
STATE_DISCONNECTING = _("Disconnecting")
STATE_UNAVAILABLE = _("Unavailable")
STATE_UNMANAGED = _("Unmanaged")
STATE_HW_BLOCKED = _("Hardware blocked")
STATE_WIFI_DISABLED = _("Wi-Fi disabled")
STATE_UNPLUGGED = _("Cable unplugged")
UNUSABLE_STATES = (STATE_UNAVAILABLE, STATE_UNMANAGED, STATE_UNPLUGGED,
                   STATE_HW_BLOCKED, STATE_WIFI_DISABLED)

# Readable names of NetworkManager permissions, used inside sentences.
PERMISSION_NAMES = {
    NM.ClientPermission.NETWORK_CONTROL: _("control the network"),
    NM.ClientPermission.SETTINGS_MODIFY_SYSTEM: _("modify system connections"),
    NM.ClientPermission.SETTINGS_MODIFY_OWN: _("modify your own connections"),
    NM.ClientPermission.ENABLE_DISABLE_WIFI: _("enable or disable Wi-Fi"),
    NM.ClientPermission.WIFI_SCAN: _("scan for Wi-Fi networks"),
}

NetworkRow = namedtuple("NetworkRow", "key name kind state signal security device profile ap active")

SECRET_XML = """<node><interface name="org.freedesktop.NetworkManager.SecretAgent">
<method name="GetSecrets"><arg type="a{sa{sv}}" direction="in"/>
<arg type="o" direction="in"/><arg type="s" direction="in"/>
<arg type="as" direction="in"/><arg type="u" direction="in"/>
<arg type="a{sa{sv}}" direction="out"/></method>
<method name="CancelGetSecrets"><arg type="o" direction="in"/>
<arg type="s" direction="in"/></method>
<method name="SaveSecrets"><arg type="a{sa{sv}}" direction="in"/>
<arg type="o" direction="in"/></method>
<method name="DeleteSecrets"><arg type="a{sa{sv}}" direction="in"/>
<arg type="o" direction="in"/></method>
</interface></node>"""


def permission_name(permission):
    return PERMISSION_NAMES.get(permission, permission.value_nick.replace("-", " "))


def security_type(ap):
    flags = ap.get_wpa_flags() | ap.get_rsn_flags()
    if flags & (ApSecurityFlags.KEY_MGMT_802_1X | ApSecurityFlags.KEY_MGMT_EAP_SUITE_B_192):
        return _("Enterprise"), None
    if flags & ApSecurityFlags.KEY_MGMT_PSK:
        return _("WPA Personal"), "wpa-psk"
    if flags & ApSecurityFlags.KEY_MGMT_SAE:
        return _("WPA3 Personal"), "sae"
    if flags & (ApSecurityFlags.KEY_MGMT_OWE | ApSecurityFlags.KEY_MGMT_OWE_TM):
        return _("Enhanced open"), "owe"
    if ap.get_flags() & ApFlags.PRIVACY:
        return _("WEP (unsupported)"), None
    return _("Open"), ""


def valid_password(password, keyMgmt):
    if keyMgmt == "wpa-psk":
        return NM.utils_wpa_psk_valid(password)
    return keyMgmt == "sae" and 1 <= len(password.encode("utf-8")) <= 63


def new_wifi_connection(row, password, remember):
    connection = NM.SimpleConnection.new()
    setting = NM.SettingConnection.new()
    setting.props.id = row.name
    setting.props.uuid = str(uuid.uuid4())
    setting.props.type = "802-11-wireless"
    setting.props.autoconnect = remember
    connection.add_setting(setting)
    wireless = NM.SettingWireless.new()
    wireless.props.ssid = row.ap.get_ssid()
    wireless.props.mode = "infrastructure"
    connection.add_setting(wireless)
    keyMgmt = security_type(row.ap)[1]
    if keyMgmt is None:
        raise ValueError(_("This Wi-Fi security type is not supported."))
    if keyMgmt:
        security = NM.SettingWirelessSecurity.new()
        security.props.key_mgmt = keyMgmt
        if keyMgmt in ("wpa-psk", "sae"):
            if not valid_password(password, keyMgmt):
                raise ValueError(_("The Wi-Fi password has an invalid length or format."))
            security.props.psk = password
            security.props.psk_flags = NM.SettingSecretFlags.NONE if remember else NM.SettingSecretFlags.NOT_SAVED
        connection.add_setting(security)
    connection.normalize()
    return connection


class NetworkBackend:
    def __init__(self, changed, status, password):
        self.changed = changed
        self.status = status
        self.password = password
        self.client = None
        self.agentReady = False
        self.closed = False
        self.busy = False
        self.pending = None
        self.secretRequest = None
        self.signalHandlers = []
        self.cancellable = Gio.Cancellable()
        self.refreshSource = 0
        NM.Client.new_async(self.cancellable, self.on_client_ready, None)

    def on_client_ready(self, source, result, data):
        try:
            self.client = NM.Client.new_finish(result)
        except GLib.Error:
            self.status(_("Cannot contact NetworkManager. Check that the NetworkManager service is running."))
            return
        if self.closed:
            return
        self.bus = self.client.get_dbus_connection()
        self.secretObjectId = self.bus.register_object(
            SECRET_PATH, Gio.DBusNodeInfo.new_for_xml(SECRET_XML).interfaces[0], self.handle_secret, None, None)
        self.client.connect("notify", self.on_notify)
        self.register_agent()
        self.changed()

    def register_agent(self):
        self.agentReady = False
        owner = self.client.get_dbus_name_owner()
        if not owner:
            return
        self.bus.call(owner, NM_PATH + "/AgentManager", NM_NAME + ".AgentManager", "RegisterWithCapabilities",
                      GLib.Variant("(su)", ("org.stormux.I38.Network", 0)), None,
                      Gio.DBusCallFlags.NONE, 10000, self.cancellable, self.on_agent_registered, owner)

    def on_agent_registered(self, bus, result, owner):
        try:
            bus.call_finish(result)
            self.agentReady = not self.closed and self.client.get_dbus_name_owner() == owner
        except GLib.Error:
            self.status(_("Cannot register the Wi-Fi password dialog. Connecting is disabled."))
        self.changed()

    def on_notify(self, obj, prop):
        if self.closed:
            return
        if prop.name == "dbus-name-owner":
            self.finish_operation(_("NetworkManager restarted. Review the connection state before trying again."))
            self.register_agent()
        self.schedule_refresh()

    def schedule_refresh(self, *args):
        if not self.closed and not self.refreshSource:
            self.refreshSource = GLib.timeout_add(250, self.flush_refresh)

    def flush_refresh(self):
        self.refreshSource = 0
        self.changed()
        return GLib.SOURCE_REMOVE

    def permission_problem(self, permissions):
        """Return a message if a permission is denied, or "" if the action can be tried.

        An AUTH result is not a problem: the session's polkit agent will ask
        for the administrator password when needed.
        """
        if not self.client or not self.client.get_nm_running():
            return _("NetworkManager is not running.")
        if self.client.get_permissions_state() != NM.Ternary.TRUE:
            return _("Waiting for NetworkManager permissions.")
        for permission in permissions:
            result = self.client.get_permission_result(permission)
            if result in (NM.ClientPermissionResult.YES, NM.ClientPermissionResult.AUTH):
                continue
            if result == NM.ClientPermissionResult.UNKNOWN:
                return _("NetworkManager has not reported whether you can {}.").format(permission_name(permission))
            return _("System policy does not allow you to {} with this account.").format(permission_name(permission))
        return ""

    def needs_password(self, permissions):
        """True if any of the actions will ask for the administrator password."""
        if not self.client or self.client.get_permissions_state() != NM.Ternary.TRUE:
            return False
        return any(self.client.get_permission_result(p) == NM.ClientPermissionResult.AUTH for p in permissions)

    def authorize(self, permissions):
        problem = self.permission_problem(permissions)
        if problem:
            self.status(problem)
            return False
        return not self.closed

    def modification_permission(self, profile):
        setting = profile.get_setting_connection()
        return MODIFY_OWN if setting.get_num_permissions() else MODIFY_SYSTEM

    def rows(self):
        for obj, handler in self.signalHandlers:
            GObject.signal_handler_disconnect(obj, handler)
        self.signalHandlers = []
        if not self.client or not self.client.get_nm_running():
            return []
        rows = []
        for device in self.client.get_devices():
            if device.get_device_type() not in (NM.DeviceType.WIFI, NM.DeviceType.ETHERNET):
                continue
            self.watch(device)
            # filter_connections() has a documented GI ownership bug. Validate
            # individually so Python never unrefs NetworkManager's profiles.
            profiles = [p for p in self.client.get_connections() if device.connection_valid(p)]
            for profile in profiles:
                self.watch(profile)
            active = device.get_active_connection()
            activeProfile = active.get_connection() if active else None
            if active:
                self.watch(active)
            if device.get_device_type() == NM.DeviceType.WIFI:
                groups = {}
                activeAp = device.get_active_access_point()
                for ap in device.get_access_points():
                    self.watch(ap)
                    ssid = ap.get_ssid()
                    if not ssid or not ssid.get_data():
                        continue
                    groupKey = (bytes(ssid.get_data()), security_type(ap)[1], security_type(ap)[0])
                    previous = groups.get(groupKey)
                    if previous is None or ap == activeAp or (previous != activeAp and ap.get_strength() > previous.get_strength()):
                        groups[groupKey] = ap
                represented = set()
                for groupKey, ap in groups.items():
                    matches = [p for p in profiles if ap.connection_valid(p)]
                    if activeProfile in matches:
                        matches.remove(activeProfile)
                        matches.insert(0, activeProfile)
                    # Keep distinct saved profiles selectable even for identical SSIDs.
                    for profile in matches or [None]:
                        if profile:
                            represented.add(profile.get_uuid())
                        connected = active if profile and activeProfile == profile else None
                        rows.append(self.make_row(device, profile, ap, connected))
                for profile in profiles:
                    if profile.get_uuid() not in represented:
                        rows.append(self.make_row(device, profile, None, active if profile == activeProfile else None))
            else:
                for profile in profiles:
                    rows.append(self.make_row(device, profile, None, active if profile == activeProfile else None))
        return sorted(rows, key=lambda row: (row.name.casefold(), row.kind, row.key))

    def watch(self, obj):
        self.signalHandlers.append((obj, obj.connect("notify", self.schedule_refresh)))

    def make_row(self, device, profile, ap, active):
        wifi = device.get_device_type() == NM.DeviceType.WIFI
        name = profile.get_id() if profile else NM.utils_ssid_to_utf8(ap.get_ssid().get_data())
        key = (device.get_path(), profile.get_uuid() if profile else bytes(ap.get_ssid().get_data()).hex() + ":" + security_type(ap)[0])
        state = STATE_CONNECTED if active and active.get_state() == NM.ActiveConnectionState.ACTIVATED else STATE_DISCONNECTED
        if active and active.get_state() == NM.ActiveConnectionState.ACTIVATING:
            state = STATE_CONNECTING
        elif active and active.get_state() == NM.ActiveConnectionState.DEACTIVATING:
            state = STATE_DISCONNECTING
        elif wifi and not ap and not active:
            state = STATE_UNAVAILABLE
        elif not device.get_managed():
            state = STATE_UNMANAGED
        elif wifi and not self.client.wireless_hardware_get_enabled():
            state = STATE_HW_BLOCKED
        elif wifi and not self.client.wireless_get_enabled():
            state = STATE_WIFI_DISABLED
        elif not wifi and not device.get_carrier():
            state = STATE_UNPLUGGED
        security = security_type(ap)[0] if ap else ""
        return NetworkRow(key, name, _("Wi-Fi") if wifi else _("Ethernet"), state,
                          "{}%".format(ap.get_strength()) if ap else "", security,
                          device, profile, ap, active)

    def connect_row(self, row, password="", remember=True):
        permissions = [NETWORK_CONTROL] + ([] if row.profile else [MODIFY_SYSTEM])
        if self.busy or not self.authorize(permissions):
            return
        if not self.agentReady:
            self.status(_("The Wi-Fi password dialog is not ready. Try again shortly."))
            return
        try:
            connection = row.profile or new_wifi_connection(row, password, remember)
        except (ValueError, GLib.Error) as error:
            self.status(str(error))
            return
        self.busy = True
        self.pending = {"uuid": connection.get_uuid(), "profile": row.profile, "device": row.device,
                        "active": None, "name": row.name}
        self.status(_("Connecting to {}…").format(row.name))
        if row.profile:
            self.client.activate_connection_async(connection, row.device, row.ap.get_path() if row.ap else None,
                                                   self.cancellable, self.on_activated, False)
        else:
            self.client.add_and_activate_connection_async(connection, row.device, row.ap.get_path(),
                                                          self.cancellable, self.on_activated, True)
        self.changed()

    def on_activated(self, client, result, isNew):
        try:
            active = client.add_and_activate_connection_finish(result) if isNew else client.activate_connection_finish(result)
        except GLib.Error:
            self.finish_operation(_("Connection could not be started. Check permissions, availability, and the Wi-Fi password."))
            return
        if not self.pending or self.closed:
            return
        self.pending["active"] = active
        active.connect("state-changed", self.on_activation_state)
        self.activationTimeout = GLib.timeout_add_seconds(120, self.on_activation_timeout)
        self.check_activation(active)

    def on_activation_state(self, active, state, reason):
        self.check_activation(active, reason)

    def check_activation(self, active, reason=0):
        if not self.pending or self.pending["active"] != active:
            return
        state = active.get_state()
        if state == NM.ActiveConnectionState.ACTIVATED:
            self.finish_operation(_("Connected to {}.").format(self.pending["name"]))
        elif state == NM.ActiveConnectionState.DEACTIVATED:
            detail = reason.value_nick.replace("-", " ") if hasattr(reason, "value_nick") else _("unknown reason")
            self.finish_operation(_("Connection failed or was cancelled ({}). Check the password and network availability.").format(detail))

    def on_activation_timeout(self):
        self.activationTimeout = 0
        self.finish_operation(_("Connection is taking longer than expected. NetworkManager may still be trying; review its current state."))
        return GLib.SOURCE_REMOVE

    def finish_operation(self, message):
        if getattr(self, "activationTimeout", 0):
            GLib.source_remove(self.activationTimeout)
            self.activationTimeout = 0
        self.cancel_secret()
        self.pending = None
        self.busy = False
        if not self.closed:
            self.status(message)
            self.changed()

    def handle_secret(self, bus, sender, path, interface, method, parameters, invocation):
        if sender != self.client.get_dbus_name_owner():
            invocation.return_dbus_error(SECRET_INTERFACE + ".PermissionDenied", "Unexpected sender")
            return
        args = parameters.unpack()
        if method == "CancelGetSecrets":
            if self.secretRequest and self.secretRequest[0] == args[0]:
                self.cancel_secret()
            invocation.return_value(GLib.Variant("()", ()))
            return
        if method in ("SaveSecrets", "DeleteSecrets"):
            # This agent never owns or stores passwords. NetworkManager owns saved secrets.
            invocation.return_value(GLib.Variant("()", ()))
            return
        settings, connectionPath, settingName, hints, flags = args
        connectionId = settings.get("connection", {}).get("uuid")
        keyMgmt = settings.get(SECURITY_SETTING, {}).get("key-mgmt")
        if (not self.pending or connectionId != self.pending["uuid"] or
                settingName != SECURITY_SETTING or keyMgmt not in ("wpa-psk", "sae") or
                not flags & int(NM.SecretAgentGetSecretsFlags.ALLOW_INTERACTION)):
            invocation.return_dbus_error(SECRET_INTERFACE + ".NoSecrets", "No credentials available for this request")
            return
        self.cancel_secret()
        self.secretRequest = (connectionPath, invocation)
        profile = self.client.get_connection_by_uuid(connectionId)
        canRemember = bool(profile and not self.permission_problem([self.modification_permission(profile)]))

        def answered(password, remember):
            if not self.secretRequest or self.secretRequest[1] != invocation:
                return
            if password is None:
                self.cancel_secret()
                return
            if not valid_password(password, keyMgmt):
                self.cancel_secret()
                self.status(_("The Wi-Fi password has an invalid length or format."))
                return
            if remember and profile:
                if not self.authorize([self.modification_permission(profile)]):
                    self.cancel_secret()
                    return
                clone = NM.SimpleConnection.new_clone(profile)
                security = clone.get_setting_wireless_security()
                security.props.psk = password
                security.props.psk_flags = NM.SettingSecretFlags.NONE
                profile.update2(clone.to_dbus(NM.ConnectionSerializationFlags.ALL), NM.SettingsUpdate2Flags.TO_DISK,
                                GLib.Variant("a{sv}", {}), self.cancellable, saved, password)
            else:
                reply(password)

        def saved(profile, result, password):
            try:
                profile.update2_finish(result)
            except GLib.Error:
                self.cancel_secret()
                self.status(_("The password could not be saved. Check your connection permissions."))
                return
            reply(password)

        def reply(password):
            if self.secretRequest and self.secretRequest[1] == invocation:
                self.secretRequest = None
                invocation.return_value(GLib.Variant("(a{sa{sv}})", ({SECURITY_SETTING: {"psk": GLib.Variant("s", password)}},)))

        self.password(self.pending["name"], keyMgmt, canRemember, answered)

    def cancel_secret(self):
        if self.secretRequest:
            request = self.secretRequest
            self.secretRequest = None
            request[1].return_dbus_error(SECRET_INTERFACE + ".UserCanceled", "Password entry cancelled")

    def disconnect_row(self, row):
        if self.busy or not row.active or not self.authorize([NETWORK_CONTROL]):
            return
        self.busy = True
        self.client.deactivate_connection_async(row.active, self.cancellable, self.on_disconnected, None)
        self.changed()

    def on_disconnected(self, client, result, data):
        try:
            client.deactivate_connection_finish(result)
            self.finish_operation(_("Disconnected. NetworkManager may automatically activate another saved connection."))
        except GLib.Error:
            self.finish_operation(_("Could not disconnect. Check your network permissions."))

    def set_wireless(self, enabled):
        if self.busy or not self.authorize([NM.ClientPermission.ENABLE_DISABLE_WIFI]):
            return
        self.busy = True
        # ALLOW_INTERACTIVE_AUTHORIZATION: if polkit requires it, the session agent asks for the password.
        self.bus.call(self.client.get_dbus_name_owner(), NM_PATH, "org.freedesktop.DBus.Properties", "Set",
                      GLib.Variant("(ssv)", (NM_NAME, "WirelessEnabled", GLib.Variant("b", enabled))), None,
                      Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION, 120000, self.cancellable,
                      self.on_wireless_set, enabled)
        self.changed()

    def on_wireless_set(self, bus, result, enabled):
        try:
            bus.call_finish(result)
            self.finish_operation(_("Wi-Fi enabled.") if enabled else _("Wi-Fi disabled."))
        except GLib.Error:
            self.finish_operation(_("Could not change Wi-Fi state. Check permissions and the hardware wireless switch."))

    def scan(self):
        if not self.authorize([NM.ClientPermission.WIFI_SCAN]):
            return
        devices = [d for d in self.client.get_devices() if isinstance(d, NM.DeviceWifi) and d.get_managed()]
        if not devices or not self.client.wireless_get_enabled():
            self.status(_("No enabled Wi-Fi adapter is available."))
            return
        self.status(_("Refreshing Wi-Fi networks…"))
        for device in devices:
            device.request_scan_async(self.cancellable, self.on_scanned, None)

    def on_scanned(self, device, result, data):
        try:
            device.request_scan_finish(result)
            self.status(_("Wi-Fi scan requested. The list will update as results arrive."))
        except GLib.Error:
            self.status(_("Wi-Fi scan could not be requested. Try again shortly."))
        self.changed()

    def close(self):
        self.closed = True
        self.cancellable.cancel()
        self.cancel_secret()
        if self.refreshSource:
            GLib.source_remove(self.refreshSource)
        if getattr(self, "activationTimeout", 0):
            GLib.source_remove(self.activationTimeout)
        for obj, handler in self.signalHandlers:
            GObject.signal_handler_disconnect(obj, handler)
        if self.client and hasattr(self, "secretObjectId"):
            owner = self.client.get_dbus_name_owner()
            if owner:
                self.bus.call(owner, NM_PATH + "/AgentManager", NM_NAME + ".AgentManager", "Unregister", None,
                              None, Gio.DBusCallFlags.NONE, 5000, None, None, None)
            self.bus.unregister_object(self.secretObjectId)
