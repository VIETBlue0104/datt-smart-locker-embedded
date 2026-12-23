#include "wifi.h"
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

const char *TAG = "SERVER";
static volatile bool s_wifi_connected = false;
static volatile bool s_connect_attempt_active = false;
static TickType_t s_last_connect_attempt = 0;

#define WIFI_RETRY_INTERVAL_MS 5000
#define WIFI_CONNECT_TIMEOUT_MS 15000

static bool wifi_has_ap(void)
{
    wifi_ap_record_t ap_info;
    return esp_wifi_sta_get_ap_info(&ap_info) == ESP_OK;
}

static void wifi_reconnect_task(void *arg)
{
    while (1) {
        TickType_t now = xTaskGetTickCount();
        TickType_t elapsed = now - s_last_connect_attempt;
        bool retry_due = !s_connect_attempt_active
            ? (s_last_connect_attempt == 0 ||
               elapsed >= pdMS_TO_TICKS(WIFI_RETRY_INTERVAL_MS))
            : elapsed >= pdMS_TO_TICKS(WIFI_CONNECT_TIMEOUT_MS);
        bool has_ap = wifi_has_ap();

        if (!has_ap) {
            s_wifi_connected = false;
        }

        if (!has_ap && retry_due) {
            s_last_connect_attempt = now;
            s_connect_attempt_active = true;

            esp_err_t err = esp_wifi_connect();
            if (err != ESP_OK && err != ESP_ERR_WIFI_STATE) {
                s_connect_attempt_active = false;
                ESP_LOGW(TAG, "Wi-Fi reconnect request failed: %s", esp_err_to_name(err));
            } else if (err == ESP_OK) {
                ESP_LOGI(TAG, "Attempting Wi-Fi reconnection");
            }
        }

        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}

static void wifi_event_handler(void *arg, esp_event_base_t event_base,
                               int32_t event_id, void *event_data)
{
    if (event_base == WIFI_EVENT && event_id == WIFI_EVENT_STA_DISCONNECTED) {
        s_wifi_connected = false;
        s_connect_attempt_active = false;
        wifi_event_sta_disconnected_t *event = event_data;
        ESP_LOGW(TAG, "Wi-Fi disconnected (reason=%d); reconnect worker will retry",
                 event != NULL ? event->reason : -1);
    } else if (event_base == IP_EVENT && event_id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *event = (ip_event_got_ip_t *)event_data;
        s_wifi_connected = true;
        s_connect_attempt_active = false;
        ESP_LOGI(TAG, "Got IP: " IPSTR, IP2STR(&event->ip_info.ip));
    }
}

bool wifi_is_connected(void)
{
    return s_wifi_connected && wifi_has_ap();
}

void flash_init() {
    esp_err_t ret = nvs_flash_init();// Khởi tạo flash để lưu trữ thông tin wifi
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND)
    {
        ESP_ERROR_CHECK(nvs_flash_erase());// Xóa flash nếu có lỗi
        ret = nvs_flash_init();// Khởi tạo lại
    }
    ESP_ERROR_CHECK(ret);// Kiểm tra lỗi

    
    ESP_ERROR_CHECK(esp_netif_init());// Khởi tạo TCP/IP adapter
    ESP_ERROR_CHECK(esp_event_loop_create_default());// Tạo event loop mặc định để xử lí sự kiện wifi và IP
}
void wifi_init_sta(const char* WIFI_SSID,const char* WIFI_PASS) {
    ESP_ERROR_CHECK(esp_netif_create_default_wifi_sta() == NULL ? ESP_FAIL : ESP_OK);
    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));

    esp_event_handler_instance_t instance_any_id;
    esp_event_handler_instance_t instance_got_ip;
    ESP_ERROR_CHECK(esp_event_handler_instance_register(WIFI_EVENT,
                                                        ESP_EVENT_ANY_ID,
                                                        &wifi_event_handler,
                                                        NULL,
                                                        &instance_any_id));
    ESP_ERROR_CHECK(esp_event_handler_instance_register(IP_EVENT,
                                                        IP_EVENT_STA_GOT_IP,
                                                        &wifi_event_handler,
                                                        NULL,
                                                        &instance_got_ip));

    wifi_config_t wifi_config = { 0 };

    
    strncpy((char *)wifi_config.sta.ssid, WIFI_SSID, sizeof(wifi_config.sta.ssid));// Copy SSID
    strncpy((char *)wifi_config.sta.password, WIFI_PASS, sizeof(wifi_config.sta.password));// Copy Password
    wifi_config.sta.scan_method = WIFI_ALL_CHANNEL_SCAN;
    wifi_config.sta.threshold.authmode = WIFI_AUTH_WPA2_PSK;// Chỉ kết nôi với AP có bảo mật WPA2 trở lên

    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &wifi_config));
    ESP_ERROR_CHECK(esp_wifi_start());

    BaseType_t task_result = xTaskCreate(wifi_reconnect_task, "wifi_reconnect",
                                         3072, NULL, 3, NULL);
    if (task_result != pdPASS) {
        ESP_LOGE(TAG, "Failed to create Wi-Fi reconnect task");
    }

    ESP_LOGI(TAG, "wifi_init_sta finished.");
    ESP_LOGI(TAG, "Connecting to SSID:%s", WIFI_SSID);
}
