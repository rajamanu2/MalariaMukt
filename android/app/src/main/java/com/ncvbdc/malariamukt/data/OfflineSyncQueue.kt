package com.ncvbdc.malariamukt.data

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.withContext
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.builtins.ListSerializer
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.serializer
import java.io.File
import java.time.Instant
import java.util.UUID

@Serializable
data class QueuedOutboxItem(
    @SerialName("client_uuid") val clientUuid: String,
    @SerialName("entity_type") val entityType: String,
    val payload: JsonObject,
    @SerialName("queued_at") val queuedAt: String,
    val label: String = "",
)

/**
 * Persistent JSON-file-backed offline outbox for ASR tribal field operations
 * (supports "case" | "inspection" | "household" | "escalation").
 */
class OfflineSyncStore(private val file: File) {
    private val lock = Any()
    private val listSer = ListSerializer(QueuedOutboxItem.serializer())

    fun listPending(): List<QueuedOutboxItem> = synchronized(lock) {
        if (!file.exists()) return emptyList()
        val raw = runCatching { file.readText() }.getOrNull().orEmpty()
        if (raw.isBlank()) return emptyList()
        runCatching { Api.json.decodeFromString(listSer, raw) }.getOrDefault(emptyList())
    }

    fun pendingCount(): Int = listPending().size

    fun enqueue(
        entityType: String,
        payload: JsonObject,
        label: String = "",
        clientUuid: String = UUID.randomUUID().toString(),
        queuedAt: String = Instant.now().toString(),
    ): QueuedOutboxItem = synchronized(lock) {
        val current = listPending().toMutableList()
        val item = QueuedOutboxItem(
            clientUuid = clientUuid,
            entityType = entityType,
            payload = payload,
            queuedAt = queuedAt,
            label = label,
        )
        current.add(item)
        persist(current)
        item
    }

    inline fun <reified T> enqueueObject(
        entityType: String,
        payloadObj: T,
        label: String = "",
        clientUuid: String = UUID.randomUUID().toString(),
    ): QueuedOutboxItem {
        val obj = Api.json.encodeToJsonElement(serializer<T>(), payloadObj).jsonObject
        return enqueue(entityType = entityType, payload = obj, label = label, clientUuid = clientUuid)
    }

    fun removeByUuids(uuids: Set<String>): Int = synchronized(lock) {
        if (uuids.isEmpty()) return pendingCount()
        val remaining = listPending().filterNot { it.clientUuid in uuids }
        persist(remaining)
        remaining.size
    }

    fun clear() = synchronized(lock) {
        persist(emptyList())
    }

    suspend fun syncAll(
        deviceId: String,
        role: String,
        submitter: suspend (OfflineSyncBatchRequest) -> OfflineSyncBatchResponse = { Api.syncBatch(it) },
    ): OfflineSyncBatchResponse = withContext(Dispatchers.IO) {
        val pending = listPending()
        if (pending.isEmpty()) {
            return@withContext OfflineSyncBatchResponse(
                deviceId = deviceId,
                syncedCount = 0,
                duplicateCount = 0,
                failedCount = 0,
                results = emptyList(),
            )
        }
        val req = OfflineSyncBatchRequest(
            deviceId = deviceId,
            role = role,
            items = pending.map {
                OfflineSyncItem(
                    clientUuid = it.clientUuid,
                    entityType = it.entityType,
                    payload = it.payload,
                )
            },
        )
        val resp = submitter(req)
        val removable = resp.results
            .filter { it.status == "synced" || it.status == "duplicate" }
            .map { it.clientUuid }
            .toSet()
        removeByUuids(removable)
        resp
    }

    private fun persist(items: List<QueuedOutboxItem>) {
        file.parentFile?.mkdirs()
        val encoded = Api.json.encodeToString(listSer, items)
        file.writeText(encoded)
    }
}

/** App-wide singleton backed by `Context.filesDir/offline_sync_queue.json`. */
object OfflineSyncQueue {
    private const val FILE_NAME = "offline_sync_queue.json"
    private val _pendingCountFlow = MutableStateFlow(0)
    val pendingCountFlow: StateFlow<Int> = _pendingCountFlow.asStateFlow()

    @Volatile
    private var storeRef: OfflineSyncStore? = null

    private fun store(context: Context): OfflineSyncStore {
        return storeRef ?: synchronized(this) {
            storeRef ?: OfflineSyncStore(File(context.applicationContext.filesDir, FILE_NAME)).also {
                storeRef = it
                _pendingCountFlow.value = it.pendingCount()
            }
        }
    }

    fun refreshCount(context: Context): Int {
        val count = store(context).pendingCount()
        _pendingCountFlow.value = count
        return count
    }

    fun pendingCount(context: Context): Int = refreshCount(context)

    fun listPending(context: Context): List<QueuedOutboxItem> {
        val list = store(context).listPending()
        _pendingCountFlow.value = list.size
        return list
    }

    fun enqueue(
        context: Context,
        entityType: String,
        payload: JsonObject,
        label: String = "",
    ): QueuedOutboxItem {
        val item = store(context).enqueue(entityType = entityType, payload = payload, label = label)
        _pendingCountFlow.value = store(context).pendingCount()
        return item
    }

    inline fun <reified T> enqueueObject(
        context: Context,
        entityType: String,
        payloadObj: T,
        label: String = "",
    ): QueuedOutboxItem {
        val obj = Api.json.encodeToJsonElement(serializer<T>(), payloadObj).jsonObject
        return enqueue(context, entityType, obj, label)
    }

    suspend fun syncAll(
        context: Context,
        deviceId: String,
        role: String,
    ): OfflineSyncBatchResponse {
        val resp = store(context).syncAll(deviceId = deviceId, role = role)
        _pendingCountFlow.value = store(context).pendingCount()
        return resp
    }
}
