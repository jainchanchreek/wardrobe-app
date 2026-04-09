import PhotosUI
import SwiftUI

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
