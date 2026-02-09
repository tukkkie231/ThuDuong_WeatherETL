"""Package setup for WeatherETL."""

from setuptools import setup, find_packages

setup(
    name="weather-etl",
    version="1.0.0",
    author="Thu Duong",
    author_email="duongtuethu2002@gmail.com",
    description="Automated ETL pipeline for weather data with scheduling, logging, and data quality checks",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/tukkkie231/ThuDuong_WeatherETL",
    packages=find_packages(),
    python_requires=">=3.11",
    install_requires=[
        "pandas>=2.1.0",
        "requests>=2.31.0",
        "PyYAML>=6.0.1",
        "schedule>=1.2.0",
        "numpy>=1.26.0",
    ],
    extras_require={
        "dev": ["pytest>=7.4.0", "pytest-cov>=4.1.0"],
    },
    entry_points={
        "console_scripts": [
            "weather-etl=main:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Topic :: Scientific/Engineering :: Atmospheric Science",
    ],
)
