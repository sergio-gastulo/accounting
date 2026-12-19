param(
    [string[]] $flags
)



<#
.SYNOPSIS
    CLI wrapper for main python scripts.

.DESCRIPTION
    The AccountingCommandLineInterface (alias: acccli) function provides a PowerShell
    interface for plotting data, interacting with the database, running SQL commands, 
    backing up the database, and showing help information.
    
    It wraps underlying Python scripts and SQLite operations for ease of use.

.PARAMETER Action
    Specifies the Action to perform. Valid Actions are:

    - 'plot'   : Plot accounting data.
    - 'db'     : Perform database-related operations: write, edit, delete, etc.
    - 'help'   : Displays this message.
    - 'sql'    : Opens SQLite for manual SQL queries.
    - 'backup' : Creates a timestamped backup of the SQLite database in the same directory.

.NOTES
    - Depends on Python and sqlite3.exe being available in the system PATH.
    - The function is aliasable with 'acccli' for convenience.

#>

$PYTHON_MODULE_NAME = "accpy"
$CONFIGURATION_FILE_NAME = "config"


function AccountingCommandLineInterface 
{
    [alias("acccli")]
    param
    (
        [Parameter(Mandatory=$true)]
        [ValidateSet("backup", "db", "help", "plot", "sql")]
        [string]$Action
    )

    $accpyDir = [System.IO.Path]::Combine($PSScriptRoot, "accpy")
    $configDir = [System.IO.Path]::Combine($PSScriptRoot, "config")
    $configPath = Join-Path -Path $configDir -ChildPath "config.json"
    $fieldsPath = Join-Path -Path $configDir -ChildPath "fields.json"
    $pyenv = [System.IO.Path]::Combine($accpyDir, ".venv", "Scripts", "python.exe")
    $pyScriptPath = Join-Path -Path $accpyDir -ChildPath "main.py"
    $databasePath = (Get-Content $configPath -Raw | ConvertFrom-Json).db_path

    foreach ($testpath in @(
        $accpyDir, 
        $configDir, 
        $configPath, 
        $fieldsPath, 
        $pyenv, 
        $pyScriptPath, 
        $databasePath)) {
        forcePathExists -Path $testpath
    }

    $pyArgs = "-i $pyScriptPath $configPath $fieldsPath $Action"
    $task = { Start-Process python.exe -ArgumentList $pyArgs }
    switch ($Action)
    {
        'plot'      { $task.Invoke() }
        'db'        { $task.Invoke() }
        'help'      { Get-Help AccountingCommandLineInterface }
        'sql'       { sqlite3.exe $databasePath }
        'backup'
        {
            $date = (get-date).ToString("yyyy-MM-dd")
            $db_name = Join-Path (Split-Path $databasePath) -ChildPath "db-backup-$date.sqlite"
            ".backup $db_name" | sqlite3.exe $databasePath
            Write-Host "Database properly backed up: $db_name" -ForegroundColor Blue
        }
    }
}


if ( $flags ) 
{
    $flags = $flags.Split(" ")
}
else 
{
    $flags = @()
}

if ( $flags -contains "health" ) 
{
    Write-Host "Flag 'health' detected. Importing Test-AccountingHealth." -ForegroundColor Blue
    Export-ModuleMember -Function Test-AccountingHealth -Alias test-acc-health
}
if ( $flags -contains "install" ) 
{
    Write-Host "Flag 'install' detected. Importing Install-Python and Install-SQLite3" -ForegroundColor Blue
    Export-ModuleMember -Function Install-Python,Install-SQLite3
} 

Write-Host "Main function imported: AccountingCommandLineInterface (aka acccli)." -ForegroundColor Blue
Export-ModuleMember -Function AccountingCommandLineInterface -Alias acccli
