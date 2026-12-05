"""Desktop applications and search ranking for the GTK app launcher."""

from dataclasses import dataclass
import unicodedata

from gi.repository import Gio, GioUnix


def normalize(text):
    return "".join(char for char in unicodedata.normalize("NFKD", text.casefold())
                   if not unicodedata.combining(char))


@dataclass(frozen=True)
class Application:
    name: str
    description: str
    identifier: str
    icon: object | None
    keywords: tuple[str, ...] = ()
    app_info: Gio.AppInfo | None = None

    def rank(self, query):
        name = normalize(self.name)
        if not query:
            return 0
        if name == query:
            return 0
        if name.startswith(query):
            return 1
        terms = query.split()
        name_words = name.split()
        if all(any(word.startswith(term) for word in name_words) for term in terms):
            return 2
        if all(term in name for term in terms):
            return 3
        metadata = normalize(" ".join((self.identifier, self.description, *self.keywords)))
        if all(term in f"{name} {metadata}" for term in terms):
            return 4
        return None


def installed():
    entries = {}
    for app_info in Gio.AppInfo.get_all():
        identifier = app_info.get_id()
        if not identifier or identifier in entries or not app_info.should_show():
            continue
        description = ""
        keywords = ()
        if isinstance(app_info, GioUnix.DesktopAppInfo):
            description = app_info.get_generic_name() or ""
            keywords = tuple(app_info.get_keywords() or ())
        entries[identifier] = Application(
            name=app_info.get_display_name(),
            description=description,
            identifier=identifier,
            icon=app_info.get_icon(),
            keywords=keywords,
            app_info=app_info,
        )
    return list(entries.values())


def results(entries, search):
    query = " ".join(normalize(search).split())
    ranked = [(rank, normalize(entry.name), entry.identifier, entry)
              for entry in entries if (rank := entry.rank(query)) is not None]
    ranked.sort(key=lambda result: result[:3])
    return [result[-1] for result in ranked]
