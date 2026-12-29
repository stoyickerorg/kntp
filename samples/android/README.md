# KNTP for Android

Run the `:samples:android` configuration from Android Studio on API 26 or newer,
or use `./gradlew :samples:android:installDebug` with a connected device.
This Jetpack Compose app depends directly on `:kntp`.

Compare the network and device clocks in UTC.

Choose **Block internet access** to pause SNTP polling and keep displaying
the last clock estimate. **Allow internet access** resumes polling only if
synchronization is enabled.
