from setuptools import setup

setup(
    name="lektor-aarc-helpers",
    version="0.1",
    py_modules=["lektor_aarc_helpers"],
    entry_points={
        "lektor.plugins": [
            "aarc-helpers = lektor_aarc_helpers:AarcHelpersPlugin",
        ]
    },
)
