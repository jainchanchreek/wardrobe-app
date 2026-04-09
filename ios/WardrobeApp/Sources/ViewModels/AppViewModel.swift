import Foundation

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
