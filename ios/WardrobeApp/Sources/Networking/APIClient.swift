import Foundation

enum APIError: LocalizedError {
    case invalidURL
    case invalidResponse
    case server(String)

    var errorDescription: String? {
        switch self {
        case .invalidURL: return "Invalid backend URL"
        case .invalidResponse: return "Unexpected response"
        case .server(let message): return message
        }
    }
}

final class APIClient {
    private let baseURL: URL
    private let session: URLSession

    init(baseURL: String = "http://127.0.0.1:8000", session: URLSession = .shared) {
        self.baseURL = URL(string: baseURL) ?? URL(string: "http://127.0.0.1:8000")!
        self.session = session
    }

    func uploadBodyPhoto(_ payload: BodyPhotoInput) async throws -> BodyPhotoResponse {
        try await request(path: "/v1/users/body-photo", method: "POST", body: payload)
    }

    func addClosetItem(_ payload: ClosetItemInput) async throws -> ClosetItem {
        try await request(path: "/v1/closet/items", method: "POST", body: payload)
    }

    func listClosetItems(userEmail: String) async throws -> [ClosetItem] {
        let query = URLQueryItem(name: "user_email", value: userEmail)
        return try await request(path: "/v1/closet/items", method: "GET", queryItems: [query])
    }

    func generateOutfits(_ payload: OutfitGenerateRequest) async throws -> [OutfitCandidate] {
        try await request(path: "/v1/outfits/generate", method: "POST", body: payload)
    }

    func createTryOnJob(_ payload: TryOnRenderRequest) async throws -> TryOnJobStatus {
        try await request(path: "/v1/tryon/render", method: "POST", body: payload)
    }

    func tryOnStatus(jobID: Int) async throws -> TryOnJobStatus {
        try await request(path: "/v1/tryon/\(jobID)", method: "GET")
    }

    func history(userEmail: String) async throws -> [HistoryItem] {
        let query = URLQueryItem(name: "user_email", value: userEmail)
        return try await request(path: "/v1/history", method: "GET", queryItems: [query])
    }

    func checkout(userEmail: String, tier: String = "pro") async throws {
        _ = try await request(path: "/v1/subscription/checkout", method: "POST", body: SubscriptionCheckoutRequest(user_email: userEmail, tier: tier)) as MessageResponse
    }

    private func request<T: Decodable>(path: String, method: String, queryItems: [URLQueryItem] = []) async throws -> T {
        var components = URLComponents(url: baseURL.appendingPathComponent(path), resolvingAgainstBaseURL: false)
        components?.queryItems = queryItems.isEmpty ? nil : queryItems
        guard let url = components?.url else { throw APIError.invalidURL }

        var request = URLRequest(url: url)
        request.httpMethod = method
        request.addValue("application/json", forHTTPHeaderField: "Content-Type")

        let (data, response) = try await session.data(for: request)
        return try decodeResponse(data: data, response: response)
    }

    private func request<T: Decodable, Body: Encodable>(path: String, method: String, body: Body) async throws -> T {
        let url = baseURL.appendingPathComponent(path)
        var request = URLRequest(url: url)
        request.httpMethod = method
        request.addValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try JSONEncoder().encode(body)

        let (data, response) = try await session.data(for: request)
        return try decodeResponse(data: data, response: response)
    }

    private func decodeResponse<T: Decodable>(data: Data, response: URLResponse) throws -> T {
        guard let httpResponse = response as? HTTPURLResponse else { throw APIError.invalidResponse }
        if !(200...299).contains(httpResponse.statusCode) {
            let message = String(data: data, encoding: .utf8) ?? "server_error"
            throw APIError.server(message)
        }
        return try JSONDecoder().decode(T.self, from: data)
    }

    private struct MessageResponse: Decodable {
        let message: String
    }
}
