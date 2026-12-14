"""Source registry. Add a new site by creating a Source subclass and listing it here."""
from .autotempest import AutoTempest
from .cargurus import CarGurus
from .edmunds import Edmunds

SOURCES = {cls.name: cls for cls in (AutoTempest, CarGurus, Edmunds)}
