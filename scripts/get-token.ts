/**
 * Run this script (with VPN on) to get a fresh auth token and save it to config.json.
 * Usage: npx ts-node scripts/get-token.ts
 */
import * as fs from 'fs';
import * as path from 'path';
import * as readline from 'readline';

const configPath = path.resolve(__dirname, '../config.json');
const cfg = JSON.parse(fs.readFileSync(configPath, 'utf-8'));

const { serverUrl, apiVersion: version, langId, deviceId, countryCode, testAccountEmail, testAccountOtp } = cfg;

const deviceInfo = {
  os: 'Linux',
  device_name: 'playwright-ci',
  device_type: 'Automation',
  app_version: 'playwright-test-runner',
};

async function ask(question: string): Promise<string> {
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  return new Promise(resolve => rl.question(question, ans => { rl.close(); resolve(ans.trim()); }));
}

async function main() {
  const email = testAccountEmail as string;

  // Step 1: send OTP
  console.log(`Sending OTP to ${email} ...`);
  const loginUrl = `${serverUrl}/api/${version}/auth/user/login-register?resend=N&lang_id=${langId}&deviceId=${deviceId}`;
  const loginRes = await fetch(loginUrl, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'x-country-code': countryCode },
    body: JSON.stringify({ email_or_mobile: email, type: 'login', ...deviceInfo }),
  });

  if (!loginRes.ok) {
    const body = await loginRes.text();
    console.error(`Login failed (${loginRes.status}): ${body}`);
    console.error('Make sure your VPN is connected to a MENA region.');
    process.exit(1);
  }
  console.log('OTP sent.');

  // Step 2: prompt for OTP (default to config value)
  const otp = await ask(`Enter OTP (press Enter to use config value "${testAccountOtp}"): `) || testAccountOtp;

  // Step 3: verify OTP
  const verifyUrl = `${serverUrl}/api/${version}/auth/user/verify_otp?lang_id=${langId}&deviceId=${deviceId}`;
  const verifyRes = await fetch(verifyUrl, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'x-country-code': countryCode },
    body: JSON.stringify({ otp, email_or_mobile: email, device_id: deviceId, ...deviceInfo }),
  });

  if (!verifyRes.ok) {
    const body = await verifyRes.text();
    console.error(`OTP verify failed (${verifyRes.status}): ${body}`);
    process.exit(1);
  }

  const json = await verifyRes.json() as any;
  const token: string | undefined   = json.token   ?? json.data?.token   ?? json.access_token;
  const refresh: string | undefined = json.refresh_token ?? json.data?.refresh_token;

  if (!token) {
    console.error('No token in response:', JSON.stringify(json, null, 2));
    process.exit(1);
  }

  // Step 4: write back to config.json
  cfg.authToken      = token;
  cfg.refreshToken   = refresh ?? '';
  cfg.tokenSavedAt   = new Date().toISOString();
  cfg.tokenExpiresAt = new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString();
  fs.writeFileSync(configPath, JSON.stringify(cfg, null, 2) + '\n');

  console.log(`\nToken saved to config.json`);
  console.log(`Token valid until: ${cfg.tokenExpiresAt}`);
  console.log(`Now run: npm test -- --project=main`);
}

main().catch(e => { console.error(e); process.exit(1); });
