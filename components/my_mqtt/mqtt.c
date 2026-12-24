#include "sdkconfig.h"
#include "mqtt.h"
#include "esp_log.h"
#include "esp_crt_bundle.h"
#include "wifi.h"
#include "cJSON.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>

// ID tủ: cấu hình bằng `idf.py menuconfig` -> Smart Locker Config -> Locker ID
// Phải trùng với cột locker_id trong bảng lockers của database
#define LOCKER_ID            CONFIG_LOCKER_ID
#define TOPIC_PREFIX         "ptit/" LOCKER_ID "/"   // vd: "ptit/LOCKER_01/"
#define HEARTBEAT_PERIOD_MS  30000
#define MQTT_KEEPALIVE_SECONDS 5

static const char *TAG = "MQTT_LIB";
static esp_mqtt_client_handle_t client = NULL;
static mqtt_data_callback_t user_data_callback = NULL;

static char status_topic[64];
static volatile bool s_connected = false;
static volatile bool s_maintenance = false;
static volatile bool s_compartment_maintenance[2] = {false, false};

bool my_mqtt_is_connected(void) {
    return s_connected && wifi_is_connected();
}

void my_mqtt_set_maintenance(bool enabled) {
    s_maintenance = enabled;
}

void my_mqtt_set_compartment_maintenance(int index, bool enabled) {
    if (index >= 0 && index < 2) {
        s_compartment_maintenance[index] = enabled;
    }
}

static bool publish_blocked(const char *topic)
{
    if (s_maintenance) {
        return true;
    }

    const char compartment_prefix[] = TOPIC_PREFIX "compartment/";
    size_t prefix_len = strlen(compartment_prefix);
    if (strncmp(topic, compartment_prefix, prefix_len) != 0) {
        return false;
    }

    char *end = NULL;
    long compartment = strtol(topic + prefix_len, &end, 10);
    if (end == topic + prefix_len || *end != '/' ||
        compartment < 1 || compartment > 2) {
        return false;
    }

    const char *kind = end + 1;
    if (strcmp(kind, "status") != 0 && strcmp(kind, "event") != 0) {
        return false;
    }
    return s_compartment_maintenance[compartment - 1];
}

// Publish nguyên văn (dùng cho status/heartbeat và các hàm publish bên dưới)
static int publish_raw(const char *topic, const char *data, int qos, int retain) {
    if (client == NULL || !my_mqtt_is_connected()) return -1;
    return esp_mqtt_client_publish(client, topic, data, 0, qos, retain);
}

// Heartbeat chạy trong task riêng, tránh publish (có thể bị chặn) trong esp_timer
static void heartbeat_task(void *arg) {
    while (1) {
        vTaskDelay(pdMS_TO_TICKS(HEARTBEAT_PERIOD_MS));
        if (my_mqtt_is_connected()) {
            // A heartbeat is disposable; QoS 0 prevents stale ONLINE messages
            // from being queued and delivered after the connection returns.
            publish_raw(status_topic, "ONLINE", 0, 1);
        }
    }
}

static void mqtt_event_handler(void *handler_args, esp_event_base_t base, int32_t event_id, void *event_data) {
    esp_mqtt_event_handle_t event = event_data;

    switch ((esp_mqtt_event_id_t)event_id) {
        case MQTT_EVENT_CONNECTED:
            if (!wifi_is_connected()) {
                s_connected = false;
                ESP_LOGW(TAG, "Ignoring MQTT connection event without Wi-Fi");
                break;
            }
            ESP_LOGI(TAG, "MQTT_EVENT_CONNECTED, locker_id=%s", LOCKER_ID);
            s_connected = true;
            publish_raw(status_topic, "ONLINE", 1, 1);
            // Nhận trạng thái retained bảo trì trước các lệnh vận hành retained.
            my_mqtt_subscribe(TOPIC_PREFIX "maintenance/locker", 1);
            my_mqtt_subscribe(TOPIC_PREFIX "maintenance/compartment", 1);
            // Chỉ subscribe topic của chính tủ này
            my_mqtt_subscribe(TOPIC_PREFIX "verified/shipper", 1);
            my_mqtt_subscribe(TOPIC_PREFIX "reserved/compartment", 1);
            my_mqtt_subscribe(TOPIC_PREFIX "verified/order", 1);
            my_mqtt_subscribe(TOPIC_PREFIX "verified/customer", 1);
            my_mqtt_subscribe(TOPIC_PREFIX "locker/open", 1);
            my_mqtt_subscribe(TOPIC_PREFIX "verified/qr_otp/failed", 1);
            break;

        case MQTT_EVENT_DISCONNECTED:
            ESP_LOGI(TAG, "MQTT_EVENT_DISCONNECTED");
            s_connected = false;
            break;

        case MQTT_EVENT_DATA: {
            ESP_LOGI(TAG, "MQTT_EVENT_DATA");
            if (!my_mqtt_is_connected()) {
                ESP_LOGW(TAG, "Ignoring MQTT data while Wi-Fi/MQTT is disconnected");
                break;
            }
            if (user_data_callback == NULL) break;

            // Bản tin bị chia mảnh -> bỏ qua (payload của dự án đều ngắn)
            if (event->total_data_len != event->data_len) {
                ESP_LOGW(TAG, "Ban tin bi chia manh, bo qua");
                break;
            }

            char topic_tmp[96] = {0};
            char data_tmp[256] = {0};
            if (event->topic_len <= 0 || event->topic_len >= (int)sizeof(topic_tmp)) {
                ESP_LOGW(TAG, "Topic qua dai, bo qua");
                break;
            }
            int dlen = event->data_len < (int)sizeof(data_tmp) - 1 ? event->data_len : (int)sizeof(data_tmp) - 1;
            memcpy(topic_tmp, event->topic, event->topic_len);
            memcpy(data_tmp, event->data, dlen);

            // "ptit/LOCKER_01/locker/open" -> "ptit/locker/open"
            // để main.c/gui.c vẫn so sánh topic như cũ
            const size_t plen = strlen(TOPIC_PREFIX);
            if (strncmp(topic_tmp, TOPIC_PREFIX, plen) != 0) {
                ESP_LOGW(TAG, "Topic la, bo qua: %s", topic_tmp);
                break;
            }
            if (event->retain &&
                strcmp(topic_tmp, TOPIC_PREFIX "maintenance/locker") != 0 &&
                strcmp(topic_tmp, TOPIC_PREFIX "maintenance/compartment") != 0) {
                ESP_LOGW(TAG, "Ignoring retained command/result: %s", topic_tmp);
                break;
            }
            char topic_out[96] = {0};
            snprintf(topic_out, sizeof(topic_out), "ptit/%s", topic_tmp + plen);
            user_data_callback(topic_out, data_tmp, dlen);
            break;
        }

        case MQTT_EVENT_ERROR:
            ESP_LOGE(TAG, "MQTT_EVENT_ERROR");
            break;
        default:
            break;
    }
}

void my_mqtt_init(const char *uri, mqtt_data_callback_t data_cb) {
    user_data_callback = data_cb;

    snprintf(status_topic, sizeof(status_topic), TOPIC_PREFIX "status");

    esp_mqtt_client_config_t mqtt_cfg = {
        .broker.address.uri = uri,
        .broker.verification.crt_bundle_attach = esp_crt_bundle_attach,
        .credentials.client_id = LOCKER_ID,     // mỗi tủ một client_id, không được trùng
        .credentials.username = CONFIG_MQTT_USERNAME[0] != '\0' ? CONFIG_MQTT_USERNAME : NULL,
        .credentials.authentication.password = CONFIG_MQTT_PASSWORD[0] != '\0' ? CONFIG_MQTT_PASSWORD : NULL,
        .session.keepalive = MQTT_KEEPALIVE_SECONDS,
        .session.last_will = {
            .topic = status_topic,
            .msg = "OFFLINE",
            .qos = 1,
            .retain = 1,
        },
    };

    client = esp_mqtt_client_init(&mqtt_cfg);
    esp_mqtt_client_register_event(client, ESP_EVENT_ANY_ID, mqtt_event_handler, NULL);
    esp_mqtt_client_start(client);

    xTaskCreate(heartbeat_task, "mqtt_heartbeat", 2048, NULL, 1, NULL);
}

static int build_device_topic(const char *topic, char *device_topic, size_t topic_size)
{
    if (topic == NULL || topic[0] == '\0' || strncmp(topic, "ptit/", 5) == 0) {
        ESP_LOGE(TAG, "Topic must be a non-empty path relative to the locker");
        return -1;
    }

    int len = snprintf(device_topic, topic_size, "%s%s", TOPIC_PREFIX, topic);
    if (len < 0 || (size_t)len >= topic_size) {
        ESP_LOGE(TAG, "Locker topic is too long");
        return -1;
    }
    return 0;
}

int my_mqtt_publish_kv(const char *topic, const char *key, const char *value, int qos) {
    if (client == NULL || topic == NULL || key == NULL) return -1;

    char device_topic[128];
    if (build_device_topic(topic, device_topic, sizeof(device_topic)) != 0) return -1;
    if (publish_blocked(device_topic)) {
        ESP_LOGW(TAG, "Publish suppressed during maintenance: %s", device_topic);
        return -1;
    }

    cJSON *root = cJSON_CreateObject();
    if (root == NULL) return -1;
    cJSON_AddStringToObject(root, "locker_id", LOCKER_ID);
    cJSON_AddStringToObject(root, key, value ? value : "");
    char *out = cJSON_PrintUnformatted(root);
    cJSON_Delete(root);
    if (out == NULL) return -1;

    int ret = publish_raw(device_topic, out, qos, 0);
    cJSON_free(out);
    return ret;
}

int my_mqtt_publish_json(const char *topic, const char *json_str, int qos) {
    if (client == NULL || topic == NULL || json_str == NULL) return -1;

    char device_topic[128];
    if (build_device_topic(topic, device_topic, sizeof(device_topic)) != 0) return -1;
    if (publish_blocked(device_topic)) {
        ESP_LOGW(TAG, "Publish suppressed during maintenance: %s", device_topic);
        return -1;
    }

    cJSON *root = cJSON_Parse(json_str);
    if (root == NULL || !cJSON_IsObject(root)) {
        cJSON_Delete(root);
        ESP_LOGW(TAG, "Payload khong phai JSON object: %s", json_str);
        return -1;
    }
    cJSON_DeleteItemFromObject(root, "locker_id");
    cJSON_AddStringToObject(root, "locker_id", LOCKER_ID);

    char *out = cJSON_PrintUnformatted(root);
    cJSON_Delete(root);
    if (out == NULL) return -1;

    int ret = publish_raw(device_topic, out, qos, 0);
    cJSON_free(out);
    return ret;
}

int my_mqtt_subscribe(const char *topic, int qos) {
    if (client == NULL) return -1;
    return esp_mqtt_client_subscribe(client, topic, qos);
}