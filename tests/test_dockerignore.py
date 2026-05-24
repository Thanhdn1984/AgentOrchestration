from pathlib import Path


def test_dockerignore_excludes_local_and_debug_artifacts():
    dockerignore = Path('.dockerignore')
    assert dockerignore.exists(), '.dockerignore must exist to keep local files out of build contexts'

    rules = dockerignore.read_text().splitlines()
    required = {
        '.env',
        '.env.*',
        '*.pem',
        '*.key',
        'secrets/',
        '*.log',
        'logs/',
        'tmp/',
        'scratch/',
        'debug/',
        '__pycache__/',
        '.pytest_cache/',
    }

    missing = sorted(required.difference(rules))
    assert not missing, f'missing dockerignore rules: {missing}'
