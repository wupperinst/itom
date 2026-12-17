# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Path setup --------------------------------------------------------------

# If extensions (or modules to document with autodoc) are in another directory,
# add these directories to sys.path here. If the directory is relative to the
# documentation root, use os.path.abspath to make it absolute, like shown here.
#
import os
import sys
sys.path.insert(0, os.path.abspath('../..'))
sys.path.insert(0, os.path.abspath('../../src'))

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'ITOM'
copyright = '2025, Wuppertal Institute for Climate, Environment and Energy'
author = 'Mathieu Saurat'
# The version is read from src/_version.py, the only place where it is written.
_version = {}
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', '_version.py')) as _f:
    exec(_f.read(), _version)
release = _version['__version__']
version = release

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [    
    'sphinx.ext.autodoc',
    'sphinx.ext.intersphinx',
    'sphinx.ext.todo',
    'sphinx.ext.coverage',
    'sphinx.ext.imgmath',
    'sphinx.ext.ifconfig',
    'sphinx.ext.viewcode',
    'myst_parser',
]

# Make autodoc display methods in the order they appear in the code istead of alphabetically
autodoc_member_order = 'bysource'
# Read the Docs installs only docs/requirements.txt. The model's dependencies are mocked so that
# autodoc can import the modules and render the docstrings (e.g. the list of constraints).
autodoc_mock_imports = ['pandas', 'numpy', 'pyomo', 'gurobipy', 'yaml', 'xlrd', 'unicodecsv']

templates_path = ['_templates']
exclude_patterns = []

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = 'sphinx_rtd_theme'
#html_static_path = ['_static']

highlight_language = 'python'

# -- Extension configuration -------------------------------------------------

# -- Options for intersphinx extension ---------------------------------------

# Example configuration for intersphinx: refer to the Python standard library.
#intersphinx_mapping = {'https://docs.python.org/': None}

# -- Options for todo extension ----------------------------------------------

# If true, `todo` and `todoList` produce output, else they produce nothing.
todo_include_todos = True