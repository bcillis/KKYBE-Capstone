from pathlib import Path

from setuptools import setup, find_packages

_readme_path = Path("src/prototype/README_APP.md")
if not _readme_path.exists():
    # Backward compatibility with older repo layout.
    _readme_path = Path("README_APP.md")

with open(_readme_path, "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="kafka-remote-storage-tester",
    version="0.1.0",
    author="KKYBE Team",
    description="A testing framework for Kafka remote storage plugins with metrics collection and cost simulation",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Testing",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "kafka-python>=2.0.2",
        "prometheus-client>=0.19.0",
        "pyyaml>=6.0.1",
        "pandas>=2.1.4",
        "numpy>=1.26.2",
        "coloredlogs>=15.0.1",
        "azure-storage-blob>=12.19.0",
        "boto3>=1.34.10",
        "requests>=2.31.0",
    ],
    entry_points={
        "console_scripts": [
            "kafka-remote-test=kafka_remote_tester.cli:main",
            "harness=harness.cli:main",
        ],
    },
)
