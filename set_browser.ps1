. "$PSScriptRoot\SFTA.ps1"

$action = $args[0]  # "brave" or "edge"

if ($action -eq "brave") {
    $progId = "BraveHTML.5DIR6VM57DUP4B5EJODXI22KUE"
    $browserName = "Brave"
} elseif ($action -eq "edge") {
    $progId = "MSEdgeHTM"
    $browserName = "Microsoft Edge"
} else {
    Write-Error "Usage: set_browser.ps1 <brave|edge>"
    exit 1
}

$extensions = @(".htm", ".html", ".xhtml", ".shtml")
$setCount = 0

foreach ($ext in $extensions) {
    try {
        Set-FTA -ProgId $progId -Extension $ext
        $setCount++
    } catch {
        Write-Output "Set $ext -> $progId FAILED: $_"
    }
}

Write-Output "Set $setCount file extensions to $browserName"

# For http/https protocols: Windows 11 kernel protection prevents programmatic changes.
# Open Settings for the user to confirm with one click.
Start-Process "ms-settings:defaultapps"
Write-Output "Opened Default Apps settings - please select $browserName as the default browser for http/https."


