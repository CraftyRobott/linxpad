from linxpad.core.launcher_state import LauncherState
from linxpad.models import Application, Folder
from linxpad.services import DesktopScanner, IconResolver
from linxpad.ui.services.search_service import SearchService


class _FakeConfig:
    def __init__(self, apps=None, folders=None):
        self.apps = apps or {}
        self.folders = folders or {}

    def load(self):
        return self.apps, self.folders

    def save(self, apps, folders):
        self.apps = apps
        self.folders = folders
        return True

    def is_empty(self):
        return not self.apps and not self.folders


def _make_state(apps=None, folders=None):
    config = _FakeConfig(apps, folders)
    icons = IconResolver()
    state = LauncherState(config, DesktopScanner(icons), icons)
    state.load()
    return state


def _app(app_id, sort_id, folder_id=None, name=None):
    return Application(
        id=app_id,
        name=name or app_id,
        exec=f"{app_id}.desktop",
        sort_id=sort_id,
        folder_id=folder_id,
    )


def test_hidden_app_is_removed_from_main_grid_without_losing_position():
    state = _make_state(
        apps={
            "first": _app("first", 0),
            "hidden": _app("hidden", 1),
            "last": _app("last", 2),
        }
    )

    state.set_app_hidden("hidden", True)

    assert [item["id"] for item in state.get_main_items()] == ["first", "last"]
    assert state.apps["hidden"].sort_id == 1

    state.set_app_hidden("hidden", False)

    assert [item["id"] for item in state.get_main_items()] == ["first", "hidden", "last"]
    assert state.apps["hidden"].sort_id == 1


def test_hidden_app_is_removed_from_folder_contents_and_preview():
    apps = {
        "visible": _app("visible", 0, folder_id="folder"),
        "hidden": _app("hidden", 1, folder_id="folder"),
    }
    folder = Folder(
        id="folder",
        name="Tools",
        app_ids=["visible", "hidden"],
        sort_id=0,
    )
    state = _make_state(apps=apps, folders={"folder": folder})

    state.set_app_hidden("hidden", True)

    assert [item["id"] for item in state.get_folder_items("folder")] == ["visible"]
    folder_item = state.get_main_items()[0]
    assert [child["id"] for child in folder_item["children"]] == ["visible"]
    assert state.apps["hidden"].folder_id == "folder"


def test_hidden_apps_are_excluded_from_application_search():
    state = _make_state(
        apps={
            "visible": _app("visible", 0, name="Example App"),
            "hidden": _app("hidden", 1, name="Example Hidden App"),
        }
    )
    state.set_app_hidden("hidden", True)

    results = SearchService(state).app_results("example")

    assert [item["id"] for item in results] == ["visible"]


def test_hidden_state_round_trips_through_application_data():
    app = _app("hidden", 0)
    state = _make_state(apps={"hidden": app})

    state.set_app_hidden("hidden", True)
    restored = Application.from_dict(state.apps["hidden"].to_dict())

    assert restored.extra["hidden"] is True
