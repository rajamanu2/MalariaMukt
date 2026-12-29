# kotlinx.serialization — keep generated serializers for @Serializable models
-keepattributes *Annotation*, InnerClasses, Signature, EnclosingMethod
-keep,includedescriptorclasses class com.ncvbdc.malariamukt.data.**$$serializer { *; }
-keepclassmembers class com.ncvbdc.malariamukt.data.** {
    *** Companion;
    kotlinx.serialization.KSerializer serializer(...);
}
-keepclasseswithmembers class com.ncvbdc.malariamukt.data.** {
    kotlinx.serialization.KSerializer serializer(...);
}
-keep class com.ncvbdc.malariamukt.data.** { *; }

# OkHttp
-dontwarn okhttp3.internal.platform.**
-dontwarn org.bouncycastle.**
-dontwarn org.conscrypt.**
-dontwarn org.openjsse.**

-keep class com.ncvbdc.malariamukt.util.UpdateCheckJobService { *; }
