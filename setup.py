from setuptools import setup, find_packages

setup(
    name="multispectral-index-calculator",
    version="1.0.0",
    description="A tool for calculating multispectral vegetation indices and extracting zonal statistics",
    author="Your Name",
    author_email="your.email@example.com",
    packages=find_packages(),
    install_requires=[
        "rasterio>=1.3.0",
        "geopandas>=0.12.0",
        "numpy>=1.21.0",
        "pandas>=1.5.0",
        "openpyxl>=3.0.9",
        "rasterstats>=0.16.0",
        "scipy>=1.9.0",
        "matplotlib>=3.5.0",
    ],
    python_requires=">=3.7",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
)
