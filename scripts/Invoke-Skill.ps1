<#
.SYNOPSIS
PowerShell runner for standalone skill repository api-stripe-billing-subscriptions.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/api-stripe-billing-subscriptions'
)

$ErrorActionPreference = 'Stop'
$SkillId = '046'
$SkillSlug = 'api-stripe-billing-subscriptions'
$RepoUrl = 'https://github.com/vbc-official/api-stripe-billing-subscriptions.git'

$RequiredInputs = @(
    @{ Field = 'Pricing Model'; Detail = 'Plans, currencies, seat-based vs flat vs metered usage, and trial rules.' },
    @{ Field = 'Entitlement Rules'; Detail = 'Access policy during past_due grace periods, cancellations (cancel_at_period_end), and downgrades.' },
    @{ Field = 'Stripe Configuration'; Detail = 'Product/Price IDs, webhook signing secret, and Customer Portal settings.' },
    @{ Field = 'Idempotency & Storage'; Detail = 'Local subscriptions, customers, and processed_stripe_events tables.' }
)
$Checklist = @(
    'Billing & processed_webhook_events database schema.',
    'Raw-body Stripe webhook endpoint with signature verification and deduplication.',
    'Explicit entitlement resolver mapping Stripe statuses to feature access.',
    'Stripe CLI (stripe trigger) integration tests covering checkout, upgrade, and payment failure.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Subscription Billing State Machines, Proration, and Webhook Sync'
            Category = 'Backend & API Architecture'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
