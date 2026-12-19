function forcePathExists
{
    param
    (
        [Parameter(Mandatory=$true, Position=0)]
        [string]
        $Path
    )
    if (-not (Test-Path $Path))
    {
        $err = "Current path '$Path' does not exist."
        Write-Error -Category InvalidArgument -ErrorAction Stop -Message $err 
    }
}


function testPythonIsInstalled
{
    $PYTHON = "python"
    $pythons = (Get-Command $PYTHON -All | Where-Object Source -NotMatch "AppData").Count
    return ($pythons -gt 0)
}

function testSQLiteIsInstalled
{
    $SQLITE = "sqlite3"
    return ((Get-Command $SQLITE -All).Count -gt 0)
}


$CONFIGURATION_DIRECTORY_NAME = "config"
$CONFIG_FILE_NAME = "config.json"
$FIELDS_FILE_NAME = "fields.json"
$PYTHON_MODULE_NAME = "accpy"
$DATABASE_KEY = "db_path"

$PROJECT_DIRECTORY = $PSScriptRoot
$CONFIGURATION_DIRECTORY = Join-Path $PROJECT_DIRECTORY $CONFIGURATION_DIRECTORY_NAME
$CONFIG_PATH = Join-Path $CONFIGURATION_DIRECTORY $CONFIG_FILE_NAME
$FIELDS_PATH = Join-Path $CONFIGURATION_DIRECTORY $FIELDS_FILE_NAME
$PYTHON_MODULE_DIRECTORY = Join-Path $PROJECT_DIRECTORY $PYTHON_MODULE_NAME
$PYTHON_ENVIRONMENT_EXECUTABLE = [IO.Path]::Combine(
    $PYTHON_MODULE_DIRECTORY,
    ".venv",
    "Scripts",
    "python.exe"
)
# NOTE: we wouldn't need this if 'backup' were run from python.
$DATABASE_PATH = (
    Get-Content $CONFIG_PATH -Raw | 
    ConvertFrom-Json | 
    Select-Object -ExpandProperty $DATABASE_KEY
)


function Test-AccountingHealth 
{
   
    $errs = [Collections.ArrayList]@()
    if (-not (testPythonIsInstalled))
    {
        $errs.Add("Python.exe is not installed on this device.")
    }

    if (-not (testSQLiteIsInstalled))
    {
        $errs.Add("SQLite.exe is not installed on this device.")
    }

    @($CONFIG_PATH, $FIELDS_PATH, $DATABASE_PATH) | ForEach-Object {
        if (-not (Test-Path $_))
        {
            $errs.Add("File $_ was not found.")
        }
    }

    if ($errs.Count -gt 0)
    {
        $err = $errs -join "`n"
        Write-Error "The following errors were found:`n$err." `
            -Category InvalidArgument `
            -ErrorAction Stop
    }
    else
    {
        Write-Host "Healthy." -ForegroundColor Green
    }

}


function launchProcessCMDColors
{
    param
    (
        [Parameter(Mandatory=$true)]
        [string]$Binary,
        [Parameter(Mandatory=$true)]
        [string[]]$Arguments
    )
    $CMD = "cmd.exe"
    Start-Process $CMD `
                    -ArgumentList "/c $Binary $Arguments" `
                    -WorkingDirectory $PROJECT_DIRECTORY
}


function launchAccountingREPL
{
    $Arguments = @(
        "-i",
        "-m",
        $PYTHON_MODULE_NAME,
        "--config-path",
        $CONFIG_PATH,
        "--fields-path",
        $FIELDS_PATH
    )
    launchProcessCMDColors -Binary $PYTHON_ENVIRONMENT_EXECUTABLE `
                           -Arguments $Arguments
}


function backupDatabase
{
    $date = (Get-Date).ToString("yyyy-MM-dd")
    $databaseDirectory = Split-Path $DATABASE_PATH -Parent
    $backupDatabaseName = "db-backup-$date.sqlite"
    $backupDatabasePath = Join-Path $databaseDirectory $backupDatabaseName
    ".backup $backupDatabasePath" | sqlite3.exe $databasePath
    Write-Host "Database properly backed up: $backupDatabasePath."
}

function launchSQLite
{
    $SQLITE = "sqlite3.exe"
    launchProcessCMDColors -Binary $SQLITE -Arguments $DATABASE_PATH
}


<#
.SYNOPSIS
    Wrapper monolith for supported operations in accounting.psm1.
.DESCRIPTION
    The AccountingFunctionOrchestrator (alias: accounting) function provides 
    a PowerShell interface for all supported operations within this module.
    This is intended to avoid installing the Python Module `accpy` in your
    Python installation.
    
.PARAMETER Action
    Specifies the Action to perform. Valid Actions are:

    - 'Backup-Database' : Backup database.
    - 'REPL'            : Launch Python's REPL with packages and variables loaded.
    - 'Help'            : Displays this message.
    - 'SQL'             : Opens SQLite for manual SQL queries in a separate Command Prompt.
    - 'Test-Health'     : Test if all the needed configurations are available.

.NOTES
    - Depends on Python and sqlite3.exe being available in the system PATH.
    - The function's alias is 'accounting' for convenience.
#>
function AccountingFunctionOrchestrator
{
    [alias("accounting")]
    param
    (
        [Parameter(Mandatory=$true)]
        [ValidateSet(
            "Backup-Database",
            "REPL",
            "Help",
            "SQL",
            "Test-Health")]
        [string]$Action
    )
    
    switch ($Action)
    {
        'REPL'
        {
            launchAccountingREPL
        }
        'Backup-Database'
        {
            backupDatabase
        }
        'Help'
        {
            Get-Help AccountingFunctionOrchestrator
        }
        'SQL'
        {
            launchSQLite
        }
        'Test-Health'
        {
            Test-AccountingHealth
        }
    }

    
}