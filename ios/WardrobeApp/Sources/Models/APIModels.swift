import Foundation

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
