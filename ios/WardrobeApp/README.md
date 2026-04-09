# WardrobeApp iOS Skeleton (SwiftUI)

This folder contains an iOS-first SwiftUI MVP client wired to the backend contract.

## Included flows

- Onboarding with email entry
- Body photo upload from Photos picker (multipart upload)
- Closet item upload from Photos picker with required category and optional color/tags
- Outfit generation and selection
- Try-on job creation + polling status
- History listing
- Freemium upgrade action

## Setup

1. Create an Xcode iOS App project named `WardrobeApp`.
2. Replace generated Swift files with `Sources/*` files from this folder.
3. Ensure your backend runs at `http://127.0.0.1:8000` or update `APIClient` base URL.
4. Run using iOS Simulator on your Mac (works without a physical iPhone).
5. For physical-device testing later, switch base URL from `127.0.0.1` to your Mac's LAN IP.
