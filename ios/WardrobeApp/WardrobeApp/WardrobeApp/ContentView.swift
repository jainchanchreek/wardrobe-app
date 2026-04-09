import PhotosUI
import SwiftUI
import UIKit
import Foundation

// MARK: - Models

enum GarmentCategory: String, CaseIterable, Codable, Identifiable {
    case top
    case bottom
    case outerwear
    case dress
    case footwear

    var id: String { rawValue }
}

struct BodyPhotoInput: Codable {
    let user_email: String
    let image_url: String
}

struct BodyPhotoResponse: Codable {
    let id: Int
    let image_url: String
    let created_at: String
}

struct ClosetItemInput: Codable {
    let user_email: String
    let image_url: String
    let category: GarmentCategory
    let color: String?
    let style_tags: [String]
}

struct ClosetItem: Codable, Identifiable {
    let id: Int
    let image_url: String
    let category: GarmentCategory
    let color: String?
    let style_tags: [String]
}

struct OutfitGenerateRequest: Codable {
    let user_email: String
    let occasion: String?
    let weather: String?
}

struct OutfitCandidate: Codable, Identifiable {
    let item_ids: [Int]
    let ai_score: Double

    var id: String { item_ids.map(String.init).joined(separator: "-") }
}

struct TryOnRenderRequest: Codable {
    let user_email: String
    let body_photo_id: Int
    let outfit_item_ids: [Int]
}

struct TryOnJobStatus: Codable {
    let job_id: Int
    let status: String
    let eta_seconds: Int?
    let result_image_url: String?
    let error_code: String?
}

struct HistoryItem: Codable, Identifiable {
    let job_id: Int
    let result_image_url: String
    let created_at: String

    var id: Int { job_id }
}

struct SubscriptionCheckoutRequest: Codable {
    let user_email: String
    let tier: String
}

// MARK: - API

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

    func uploadBodyPhoto(
        userEmail: String,
        imageData: Data,
        fileName: String = "body.jpg",
        mimeType: String = "image/jpeg"
    ) async throws -> BodyPhotoResponse {
        try await multipartRequest(
            path: "/v1/users/body-photo/upload",
            fields: ["user_email": userEmail],
            fileFieldName: "image",
            fileName: fileName,
            mimeType: mimeType,
            fileData: imageData
        )
    }

    func addClosetItem(_ payload: ClosetItemInput) async throws -> ClosetItem {
        try await request(path: "/v1/closet/items", method: "POST", body: payload)
    }

    func addClosetItem(
        userEmail: String,
        category: GarmentCategory,
        color: String?,
        styleTags: [String],
        imageData: Data,
        fileName: String = "closet-item.jpg",
        mimeType: String = "image/jpeg"
    ) async throws -> ClosetItem {
        var fields: [String: String] = [
            "user_email": userEmail,
            "category": category.rawValue,
            "style_tags": styleTags.joined(separator: ",")
        ]
        if let color, !color.isEmpty {
            fields["color"] = color
        }

        return try await multipartRequest(
            path: "/v1/closet/items/upload",
            fields: fields,
            fileFieldName: "image",
            fileName: fileName,
            mimeType: mimeType,
            fileData: imageData
        )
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

    private func multipartRequest<T: Decodable>(
        path: String,
        fields: [String: String],
        fileFieldName: String,
        fileName: String,
        mimeType: String,
        fileData: Data
    ) async throws -> T {
        let boundary = "Boundary-\(UUID().uuidString)"
        let url = baseURL.appendingPathComponent(path)

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.addValue("multipart/form-data; boundary=\(boundary)", forHTTPHeaderField: "Content-Type")

        request.httpBody = buildMultipartBody(
            boundary: boundary,
            fields: fields,
            fileFieldName: fileFieldName,
            fileName: fileName,
            mimeType: mimeType,
            fileData: fileData
        )

        let (data, response) = try await session.data(for: request)
        return try decodeResponse(data: data, response: response)
    }

    private func buildMultipartBody(
        boundary: String,
        fields: [String: String],
        fileFieldName: String,
        fileName: String,
        mimeType: String,
        fileData: Data
    ) -> Data {
        var body = Data()
        let lineBreak = "\r\n"

        for (key, value) in fields {
            body.append("--\(boundary)\(lineBreak)".data(using: .utf8)!)
            body.append("Content-Disposition: form-data; name=\"\(key)\"\(lineBreak)\(lineBreak)".data(using: .utf8)!)
            body.append("\(value)\(lineBreak)".data(using: .utf8)!)
        }

        body.append("--\(boundary)\(lineBreak)".data(using: .utf8)!)
        body.append("Content-Disposition: form-data; name=\"\(fileFieldName)\"; filename=\"\(fileName)\"\(lineBreak)".data(using: .utf8)!)
        body.append("Content-Type: \(mimeType)\(lineBreak)\(lineBreak)".data(using: .utf8)!)
        body.append(fileData)
        body.append(lineBreak.data(using: .utf8)!)
        body.append("--\(boundary)--\(lineBreak)".data(using: .utf8)!)

        return body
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

// MARK: - ViewModel

@MainActor
final class AppViewModel: ObservableObject {
    @Published var email = ""
    @Published var bodyPhotoURL = ""
    @Published var bodyPhotoID: Int?
    @Published var bodyPhotoPreviewData: Data?

    @Published var closetItems: [ClosetItem] = []
    @Published var outfits: [OutfitCandidate] = []
    @Published var history: [HistoryItem] = []

    @Published var uploadImageURL = ""
    @Published var closetImagePreviewData: Data?
    @Published var selectedCategory: GarmentCategory = .top
    @Published var color = ""
    @Published var styleTags = ""

    @Published var selectedOutfit: OutfitCandidate?
    @Published var currentJob: TryOnJobStatus?
    @Published var lastResultImageURL: String?

    @Published var isLoading = false
    @Published var errorMessage: String?
    @Published var isPro = false

    let api = APIClient()

    func saveBodyPhoto() async {
        guard !email.isEmpty else { return }
        isLoading = true
        defer { isLoading = false }
        do {
            let response: BodyPhotoResponse
            if let data = bodyPhotoPreviewData {
                response = try await api.uploadBodyPhoto(userEmail: email, imageData: data)
            } else if !bodyPhotoURL.isEmpty {
                response = try await api.uploadBodyPhoto(.init(user_email: email, image_url: bodyPhotoURL))
            } else {
                errorMessage = "Select a photo first."
                return
            }
            bodyPhotoID = response.id
            errorMessage = nil
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func addClosetItem() async {
        guard !email.isEmpty else { return }
        isLoading = true
        defer { isLoading = false }

        let tags = styleTags
            .split(separator: ",")
            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            .filter { !$0.isEmpty }

        do {
            if let imageData = closetImagePreviewData {
                _ = try await api.addClosetItem(
                    userEmail: email,
                    category: selectedCategory,
                    color: color.isEmpty ? nil : color,
                    styleTags: tags,
                    imageData: imageData
                )
            } else if !uploadImageURL.isEmpty {
                _ = try await api.addClosetItem(
                    .init(
                        user_email: email,
                        image_url: uploadImageURL,
                        category: selectedCategory,
                        color: color.isEmpty ? nil : color,
                        style_tags: tags
                    )
                )
            } else {
                errorMessage = "Select a clothing image first."
                return
            }
            uploadImageURL = ""
            closetImagePreviewData = nil
            color = ""
            styleTags = ""
            try await refreshCloset()
            errorMessage = nil
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func refreshCloset() async throws {
        closetItems = try await api.listClosetItems(userEmail: email)
    }

    func generateOutfits() async {
        guard !email.isEmpty else { return }
        isLoading = true
        defer { isLoading = false }
        do {
            outfits = try await api.generateOutfits(.init(user_email: email, occasion: nil, weather: nil))
            selectedOutfit = outfits.first
            errorMessage = nil
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func runTryOn() async {
        guard let bodyPhotoID, let selectedOutfit else { return }
        isLoading = true
        defer { isLoading = false }
        do {
            currentJob = try await api.createTryOnJob(
                .init(user_email: email, body_photo_id: bodyPhotoID, outfit_item_ids: selectedOutfit.item_ids)
            )
            try await pollJobUntilDone()
            try await fetchHistory()
            errorMessage = nil
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func upgradeToPro() async {
        guard !email.isEmpty else { return }
        isLoading = true
        defer { isLoading = false }
        do {
            try await api.checkout(userEmail: email, tier: "pro")
            isPro = true
            errorMessage = nil
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func fetchHistory() async throws {
        history = try await api.history(userEmail: email)
    }

    private func pollJobUntilDone() async throws {
        guard let jobID = currentJob?.job_id else { return }

        for _ in 0..<15 {
            let status = try await api.tryOnStatus(jobID: jobID)
            currentJob = status
            if status.status == "succeeded" {
                lastResultImageURL = status.result_image_url
                return
            }
            if status.status == "failed" {
                throw APIError.server(status.error_code ?? "tryon_failed")
            }
            try await Task.sleep(nanoseconds: 1_000_000_000)
        }
        throw APIError.server("tryon_timeout")
    }
}

// MARK: - Views

struct ContentView: View {
    @StateObject private var viewModel = AppViewModel()

    var body: some View {
        TabView {
            OnboardingView(viewModel: viewModel)
                .tabItem { Label("Onboarding", systemImage: "person.crop.circle") }

            ClosetView(viewModel: viewModel)
                .tabItem { Label("Closet", systemImage: "tshirt") }

            OutfitView(viewModel: viewModel)
                .tabItem { Label("Try-On", systemImage: "sparkles") }

            HistoryView(viewModel: viewModel)
                .tabItem { Label("History", systemImage: "clock.arrow.circlepath") }
        }
        .overlay(alignment: .bottom) {
            if viewModel.isLoading {
                ProgressView("Working...")
                    .padding(10)
                    .background(.thinMaterial)
                    .clipShape(RoundedRectangle(cornerRadius: 10))
                    .padding(.bottom, 8)
            }
        }
    }
}

struct OnboardingView: View {
    @ObservedObject var viewModel: AppViewModel
    @State private var selectedBodyPhoto: PhotosPickerItem?

    var body: some View {
        Form {
            Section("Account") {
                TextField("Email", text: $viewModel.email)
                    .textInputAutocapitalization(.never)
                    .keyboardType(.emailAddress)
            }

            Section("Body Photo") {
                PhotosPicker(selection: $selectedBodyPhoto, matching: .images) {
                    Text("Select Body Photo")
                }
                .onChange(of: selectedBodyPhoto) { _, newValue in
                    Task {
                        if let data = try? await newValue?.loadTransferable(type: Data.self) {
                            viewModel.bodyPhotoPreviewData = data
                        }
                    }
                }

                if let data = viewModel.bodyPhotoPreviewData,
                   let image = UIImage(data: data) {
                    Image(uiImage: image)
                        .resizable()
                        .scaledToFit()
                        .frame(height: 180)
                }

                TextField("Or body photo URL (fallback)", text: $viewModel.bodyPhotoURL)
                    .textInputAutocapitalization(.never)

                Button("Upload Body Photo") {
                    Task { await viewModel.saveBodyPhoto() }
                }

                if let id = viewModel.bodyPhotoID {
                    Text("Uploaded photo id: \(id)")
                }
            }

            Section("Subscription") {
                Text(viewModel.isPro ? "Pro active" : "Free tier: 5 try-ons/day")
                if !viewModel.isPro {
                    Button("Upgrade to Pro") {
                        Task { await viewModel.upgradeToPro() }
                    }
                }
            }

            if let error = viewModel.errorMessage {
                Text(error).foregroundStyle(.red)
            }
        }
    }
}

struct ClosetView: View {
    @ObservedObject var viewModel: AppViewModel
    @State private var selectedClosetPhoto: PhotosPickerItem?

    var body: some View {
        NavigationStack {
            Form {
                Section("Add Clothing Item") {
                    PhotosPicker(selection: $selectedClosetPhoto, matching: .images) {
                        Text("Select Clothing Photo")
                    }
                    .onChange(of: selectedClosetPhoto) { _, newValue in
                        Task {
                            if let data = try? await newValue?.loadTransferable(type: Data.self) {
                                viewModel.closetImagePreviewData = data
                            }
                        }
                    }

                    if let data = viewModel.closetImagePreviewData,
                       let image = UIImage(data: data) {
                        Image(uiImage: image)
                            .resizable()
                            .scaledToFit()
                            .frame(height: 160)
                    }

                    TextField("Or image URL (fallback)", text: $viewModel.uploadImageURL)
                        .textInputAutocapitalization(.never)
                    Picker("Category", selection: $viewModel.selectedCategory) {
                        ForEach(GarmentCategory.allCases) { category in
                            Text(category.rawValue.capitalized).tag(category)
                        }
                    }
                    TextField("Color (optional)", text: $viewModel.color)
                    TextField("Style tags comma-separated", text: $viewModel.styleTags)
                    Button("Add to Closet") {
                        Task { await viewModel.addClosetItem() }
                    }
                }

                Section("Your Closet") {
                    if viewModel.closetItems.isEmpty {
                        Text("No items yet")
                    } else {
                        ForEach(viewModel.closetItems) { item in
                            VStack(alignment: .leading) {
                                Text(item.category.rawValue.capitalized)
                                    .font(.headline)
                                Text(item.image_url)
                                    .font(.caption)
                                    .foregroundStyle(.secondary)
                                if let color = item.color {
                                    Text("Color: \(color)")
                                        .font(.caption)
                                }
                            }
                        }
                    }
                }
            }
            .navigationTitle("Closet")
            .task {
                guard !viewModel.email.isEmpty else { return }
                try? await viewModel.refreshCloset()
            }
        }
    }
}

struct OutfitView: View {
    @ObservedObject var viewModel: AppViewModel

    var body: some View {
        NavigationStack {
            VStack(spacing: 16) {
                Button("Generate Outfit Suggestions") {
                    Task { await viewModel.generateOutfits() }
                }
                .buttonStyle(.borderedProminent)

                List(viewModel.outfits) { outfit in
                    HStack {
                        VStack(alignment: .leading) {
                            Text("Items: \(outfit.item_ids.map(String.init).joined(separator: ", "))")
                            Text("Score: \(outfit.ai_score, specifier: "%.2f")")
                                .font(.caption)
                                .foregroundStyle(.secondary)
                        }
                        Spacer()
                        if viewModel.selectedOutfit?.id == outfit.id {
                            Image(systemName: "checkmark.circle.fill")
                                .foregroundStyle(.green)
                        }
                    }
                    .contentShape(Rectangle())
                    .onTapGesture { viewModel.selectedOutfit = outfit }
                }

                Button("Run Try-On") {
                    Task { await viewModel.runTryOn() }
                }
                .buttonStyle(.borderedProminent)
                .disabled(viewModel.selectedOutfit == nil || viewModel.bodyPhotoID == nil)

                if let job = viewModel.currentJob {
                    Text("Job \(job.job_id): \(job.status)")
                        .font(.caption)
                }

                if let url = viewModel.lastResultImageURL {
                    VStack(alignment: .leading) {
                        Text("Result Image")
                            .font(.headline)
                        Link(url, destination: URL(string: url)!)
                            .font(.caption)
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.horizontal)
                }
            }
            .navigationTitle("Virtual Try-On")
            .padding()
        }
    }
}

struct HistoryView: View {
    @ObservedObject var viewModel: AppViewModel

    var body: some View {
        NavigationStack {
            List(viewModel.history) { item in
                VStack(alignment: .leading) {
                    Text("Job \(item.job_id)")
                        .font(.headline)
                    Link(item.result_image_url, destination: URL(string: item.result_image_url)!)
                        .font(.caption)
                    Text(item.created_at)
                        .font(.caption2)
                        .foregroundStyle(.secondary)
                }
            }
            .navigationTitle("History")
            .task {
                guard !viewModel.email.isEmpty else { return }
                try? await viewModel.fetchHistory()
            }
        }
    }
}

#Preview {
    ContentView()
}
