import { NextResponse } from 'next/server';
import { exec } from 'child_process';
import { promisify } from 'util';

const execAsync = promisify(exec);

export async function POST(req: Request) {
    try {
        const data = await req.json();
        const { mode, targetAddress, walletFile } = data;

        // Security Note: In production, rigorous sanitization over targetAddress and walletFile is strictly enforced!
        // For this demonstration prototype:
        let cmd = `../../../venv/bin/python ../../../recover.py --mode ${mode} --wallet-file ${walletFile}`;
        if (mode === 'seed' && targetAddress) {
            cmd += ` --target-address ${targetAddress}`;
        }

        const { stdout, stderr } = await execAsync(cmd);

        return NextResponse.json({ success: true, log: stdout, error: stderr });
    } catch (error) {
        return NextResponse.json({ success: false, error: String(error) }, { status: 500 });
    }
}
