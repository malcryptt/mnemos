export default function Home() {
    return (
        <main className="flex min-h-screen flex-col items-center justify-center p-8 bg-gray-950">
            <div className="max-w-2xl text-center space-y-6">
                <h1 className="text-5xl font-extrabold tracking-tight text-white">Mnemos</h1>
                <p className="text-xl text-gray-400">
                    AI-assisted local crypto wallet recovery. <br />
                    <span className="text-gray-500 text-base">Built by red teamers. Secured before it ships.</span>
                </p>

                <div className="pt-8">
                    <button className="px-8 py-4 bg-indigo-600 hover:bg-indigo-500 rounded-lg text-white font-semibold transition shadow-lg shadow-indigo-600/30">
                        Start Recovery Wizard
                    </button>
                </div>

                <div className="mt-12 text-sm text-gray-600 text-left border border-gray-800 p-6 rounded-xl bg-gray-900/50">
                    <h3 className="font-bold text-gray-400 mb-2">Notice: Local Execution Only</h3>
                    <p>
                        Mnemos uses a strict boundary separating its inference layer from its verification layer.
                        Your exact seed fragments and targeted cryptographic hashes are evaluated locally and are NEVER transmitted to OpenRouter or any remote server.
                    </p>
                </div>
            </div>
        </main>
    );
}
