"""Version of the ITOM framework.

This is the only place where the version number is written. It follows Semantic Versioning,
adapted to a model framework (see RELEASING.md):

* MAJOR: existing inputs (Excel input format, config keys) or output formats stop working.
* MINOR: new, backward compatible features, or a fix that changes model results.
* PATCH: fixes and speed-ups that do not change results of scenarios that worked before.
"""

__version__ = "1.0.0"
