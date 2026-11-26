$ErrorActionPreference = 'Stop'
py -3 "$PSScriptRoot\portable.py" @args
exit $LASTEXITCODE
