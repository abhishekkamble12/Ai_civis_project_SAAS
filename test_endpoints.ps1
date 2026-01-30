# PowerShell script to test all FastAPI endpoints
$baseUrl = "http://localhost:8000"

Write-Host "Testing FastAPI Endpoints..." -ForegroundColor Cyan
Write-Host ""

# Test 1: Health check
Write-Host "1. Testing RAG health check..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$baseUrl/v1/rag/health" -Method Get
    Write-Host "✓ RAG Health: $($response.message)" -ForegroundColor Green
} catch {
    Write-Host "✗ RAG Health failed: $($_.Exception.Message)" -ForegroundColor Red
}
Write-Host ""

# Test 2: Voice status
Write-Host "2. Testing voice status..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$baseUrl/v1/voice/status" -Method Get
    Write-Host "✓ Voice Status: $($response.message)" -ForegroundColor Green
} catch {
    Write-Host "✗ Voice Status failed: $($_.Exception.Message)" -ForegroundColor Red
}
Write-Host ""

# Test 3: Chat endpoint with valid request
Write-Host "3. Testing /v1/chat with valid request..." -ForegroundColor Yellow
try {
    $body = @{
        message = "Hello, how are you?"
        user_id = "test-user"
        session_id = "test-session"
    } | ConvertTo-Json

    $response = Invoke-RestMethod -Uri "$baseUrl/v1/chat" -Method Post -Body $body -ContentType "application/json"
    Write-Host "✓ Chat successful. Reply: $($response.reply.Substring(0, [Math]::Min(50, $response.reply.Length)))..." -ForegroundColor Green
} catch {
    Write-Host "✗ Chat failed: $($_.Exception.Message)" -ForegroundColor Red
}
Write-Host ""

# Test 4: Chat endpoint with empty message (should fail with 422)
Write-Host "4. Testing /v1/chat with empty message (expecting validation error)..." -ForegroundColor Yellow
try {
    $body = @{
        user_id = "test-user"
    } | ConvertTo-Json

    $response = Invoke-RestMethod -Uri "$baseUrl/v1/chat" -Method Post -Body $body -ContentType "application/json"
    Write-Host "✗ Validation should have failed!" -ForegroundColor Red
} catch {
    if ($_.Exception.Response.StatusCode -eq 422) {
        Write-Host "✓ Validation error correctly returned (422)" -ForegroundColor Green
    } else {
        Write-Host "✗ Unexpected error: $($_.Exception.Message)" -ForegroundColor Red
    }
}
Write-Host ""

# Test 5: Chat stream endpoint
Write-Host "5. Testing /v1/chat/stream with valid request..." -ForegroundColor Yellow
try {
    $body = @{
        message = "Hello stream"
        user_id = "test-user"
        session_id = "test-session-stream"
    } | ConvertTo-Json

    $response = Invoke-WebRequest -Uri "$baseUrl/v1/chat/stream" -Method Post -Body $body -ContentType "application/json"
    Write-Host "✓ Stream endpoint successful (Status: $($response.StatusCode))" -ForegroundColor Green
} catch {
    Write-Host "✗ Stream failed: $($_.Exception.Message)" -ForegroundColor Red
}
Write-Host ""

# Test 6: Chat history
Write-Host "6. Testing /v1/history endpoint..." -ForegroundColor Yellow
try {
    $response = Invoke-RestMethod -Uri "$baseUrl/v1/history/test-session" -Method Get
    Write-Host "✓ History retrieved: $($response.messages.Count) messages" -ForegroundColor Green
} catch {
    Write-Host "✗ History failed: $($_.Exception.Message)" -ForegroundColor Red
}
Write-Host ""

Write-Host "Testing complete!" -ForegroundColor Cyan
