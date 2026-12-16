<#
  Dựng lại database Phantom Barber từ đầu: schema + dữ liệu tham chiếu + dữ liệu mẫu.
  Ví dụ:
    .\run_init.ps1                                   # DB mới / DB trống (.\P1MAN, PhantomBarberDb)
    .\run_init.ps1 -Reset                            # XÓA SẠCH mọi bảng rồi dựng lại (mất dữ liệu!)
    .\run_init.ps1 -Database PhantomBarberDb_Test -Reset -NoSample   # chỉ schema + tham chiếu
  Cần sqlcmd và đăng nhập Windows (-E).
#>
param(
  [string]$Server = '.\P1MAN',
  [string]$Database = 'PhantomBarberDb',
  [switch]$Reset,
  [switch]$NoSample
)
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
function Run([string]$file) {
  Write-Host "==> $file"
  & sqlcmd -S $Server -d $Database -E -C -b -i (Join-Path $here $file)
  if ($LASTEXITCODE -ne 0) { throw "Lỗi khi chạy $file" }
}
& sqlcmd -S $Server -d master -E -C -b -Q "IF DB_ID(N'$Database') IS NULL CREATE DATABASE [$Database];"
if ($LASTEXITCODE -ne 0) { throw 'Không tạo/kiểm tra được database' }
if ($Reset) { Run '00_drop_all.sql' }
Run '01_schema_v4_3.sql'
Run '02_seed_reference_v4_3.sql'
if (-not $NoSample) { Run '03_seed_sample_data.sql' }
Write-Host 'Xong. Đăng nhập thử: 0900000001 / Admin@123'
