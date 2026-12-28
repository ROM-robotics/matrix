import Foundation
import Security

/// Stores cloud transcription provider API keys in the iOS Keychain.
enum CloudKeyStore {
    private static var service: String {
        Bundle.main.bundleIdentifier ?? "BurmeseASRProbe"
    }

    private static func account(for model: ASRModel) -> String? {
        switch model {
        case .geminiTranscribe:
            return "gemini-api-key"
        case .openAITranscribe:
            return "openai-api-key"
        case .openCodeTranscribe:
            return "opencode-api-key"
        case .appleSpeech:
            return nil
        }
    }

    private static func baseQuery(for model: ASRModel) -> [String: Any]? {
        guard let account = account(for: model) else { return nil }
        return [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service,
            kSecAttrAccount as String: account
        ]
    }

    static func load(for model: ASRModel) -> String {
        guard var query = baseQuery(for: model) else { return "" }
        query[kSecReturnData as String] = true
        query[kSecMatchLimit as String] = kSecMatchLimitOne
        var item: CFTypeRef?
        let status = SecItemCopyMatching(query as CFDictionary, &item)
        guard status == errSecSuccess, let data = item as? Data,
              let value = String(data: data, encoding: .utf8) else {
            return ""
        }
        return value
    }

    @discardableResult
    static func save(_ value: String, for model: ASRModel) -> Bool {
        guard let query = baseQuery(for: model) else { return false }
        let trimmed = value.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return delete(for: model) }
        guard let data = trimmed.data(using: .utf8) else { return false }

        SecItemDelete(query as CFDictionary)
        var attributes = query
        attributes[kSecValueData as String] = data
        attributes[kSecAttrAccessible as String] = kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly
        return SecItemAdd(attributes as CFDictionary, nil) == errSecSuccess
    }

    @discardableResult
    static func delete(for model: ASRModel) -> Bool {
        guard let query = baseQuery(for: model) else { return false }
        let status = SecItemDelete(query as CFDictionary)
        return status == errSecSuccess || status == errSecItemNotFound
    }
}
