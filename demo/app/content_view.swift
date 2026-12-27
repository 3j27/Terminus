import SwiftUI
import UIKit

final class ConsoleModel: ObservableObject {
    @Published var lines: [String] = []
    private var pending: [String] = []
    private let lock = NSLock()
    private var flushScheduled = false

    private func shouldShow(_ line: String) -> Bool {
        let trimmed = line.trimmingCharacters(in: .whitespacesAndNewlines)
        if trimmed.isEmpty { return false }
        let noise = [
            "write64_max", "write64_exact", "READ_SETUP", "zero64",
            "bootstrap_write64", "EXACT_SCRATCH", "CLEAN_READ",
            "kread64 HOSTNAME", "KRW_API kwrite64_exact",
            "KRW_API kreadbuf", "KRW_API kmax64",
            "RC DUO IO phase=transport-quiesce",
        ]
        return !noise.contains(where: { trimmed.hasPrefix($0) })
    }

    func reset() {
        lock.lock()
        pending.removeAll()
        flushScheduled = false
        lock.unlock()
        lines = []
    }

    func enqueue(_ line: String) {
        guard shouldShow(line) else { return }
        let trimmed = line.trimmingCharacters(in: .whitespacesAndNewlines)
        lock.lock()
        pending.append(trimmed)
        let schedule = !flushScheduled
        if schedule { flushScheduled = true }
        lock.unlock()
        if schedule {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.25) {
                self.flush()
            }
        }
    }

    private func flush() {
        lock.lock()
        let batch = pending
        pending.removeAll()
        flushScheduled = false
        lock.unlock()
        guard !batch.isEmpty else { return }
        lines.append(contentsOf: batch)
        if lines.count > 30 {
            lines.removeFirst(lines.count - 30)
        }
    }
}

struct ContentView: View {
    private enum Phase: Int {
        case idle = 0
        case kaslr = 1
        case exploit = 2
        case find = 3
        case remote = 4        // remotecall'ing... (1/3)
        case done = 5
        case failed = 6
        case remote2 = 7       // remotecall'ing... (2/3)
        case remote3 = 8       // remotecall'ing... (3/3)
    }

    @State private var phase: Phase = .idle
    @StateObject private var console = ConsoleModel()

    private var title: String {
        switch phase {
        case .idle: return "do it"
        case .failed: return "failed — reboot and try again"
        case .kaslr: return "defeating kASLR..."
        case .exploit: return "running exploit..."
        case .find: return "finding SpringBoard..."
        case .remote: return "remotecalling... (1/3)"
        case .remote2: return "remotecalling... (2/3)"
        case .remote3: return "remotecalling... (3/3)"
        case .done: return "done!"
        }
    }

    private var isEnabled: Bool {
        phase == .idle || phase == .done || phase == .failed
    }

    private var isBlue: Bool {
        phase == .idle || phase == .done
    }

    private var consoleText: String {
        console.lines.isEmpty
            ? "Terminus console\nTap \"do it\" to start the exploit."
            : console.lines.joined(separator: "\n")
    }

    var body: some View {
        VStack(spacing: 0) {
            ScrollViewReader { proxy in
                ScrollView {
                    Text(consoleText)
                        .font(.system(size: 8, weight: .regular, design: .monospaced))
                        .foregroundColor(.white)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(.horizontal, 8)
                        .padding(.vertical, 6)
                        .id("console-bottom")
                }
                .background(Color.black)
                .onChange(of: console.lines.count) { _, _ in
                    proxy.scrollTo("console-bottom", anchor: .bottom)
                }
            }
            Divider()
            Button(action: run) {
                Text(title)
                    .font(.system(size: 15, weight: .medium, design: .monospaced))
                    .foregroundColor(isBlue ? .blue : .primary)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 12)
            }
            .buttonStyle(.plain)
            .disabled(!isEnabled)
            .background(Color(uiColor: .systemBackground))
        }
        .navigationTitle("Terminus PoC")
        .navigationBarTitleDisplayMode(.inline)
        .onAppear {
            if CommandLine.arguments.contains("--auto-run") {
                // Give the first frame a moment to render before starting.
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
                    run()
                }
            }
        }
    }

    private func run() {
        guard isEnabled else { return }
        phase = .kaslr
        console.reset()
        // Long exploit phases: keep the display from sleeping mid-run.
        UIApplication.shared.isIdleTimerDisabled = true
        RemoteCallRunWithLog({ newPhase in
            DispatchQueue.main.async {
                if let mapped = Phase(rawValue: Int(newPhase.rawValue)) {
                    phase = mapped
                    if mapped == .failed {
                        UIApplication.shared.isIdleTimerDisabled = false
                    } else if mapped == .done {
                        // Drop to the Home Screen so the SpringBoard overlay
                        // is what remains on screen, then exit the app.
                        DispatchQueue.main.asyncAfter(deadline: .now() + 1) {
                            UIApplication.shared.perform(
                                NSSelectorFromString("suspend"))
                            DispatchQueue.main.asyncAfter(
                                deadline: .now() + 0.5) {
                                exit(0)
                            }
                        }
                    }
                }
            }
        }, { line in
            console.enqueue(line ?? "")
        })
    }
}
