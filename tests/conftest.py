def pytest_addoption(parser):
    parser.addoption("--all-verses", action="store_true", default=False,
                     help="layout-test every curated Quran verse (slow)")
