"""
Setup script for LiveKit Interrupt Handler
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="livekit-interrupt-handler",
    version="1.0.0",
    author="SalesCode.ai Qualifier",
    description="Intelligent filler word filtering for LiveKit voice agents",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "livekit-agents>=0.8.0",
        "livekit>=0.11.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
            "black>=23.0.0",
            "mypy>=1.0.0",
            "ruff>=0.1.0",
        ],
        "plugins": [
            "livekit-plugins-openai>=0.6.0",
            "livekit-plugins-deepgram>=0.6.0",
            "livekit-plugins-silero>=0.6.0",
        ],
    },
)

