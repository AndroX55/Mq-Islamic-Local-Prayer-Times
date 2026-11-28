# Mq Islamic Local Prayer Times

The Mq-Islamic-Local-Prayer-Times is a Home Assistant integration designed to calculate Islamic prayer times locally, without the need for an internet connection. It utilizes the calculations based on the method developed by Dr. Eng. Rinto Anugraha NQZ, S.Si., M.Si. All credit goes to him ( Learn more about [Dr. Rinto Anugraha's calculations](https://rintoanugraha.staff.ugm.ac.id/) ).

This integration is ideal for users who require reliable, locally computed Islamic prayer times for their Home Assistant setup.

# Features
- **Local Calculation**: Computes prayer times and Hijri dates locally (offline), ensuring reliability and privacy.
- **Customizable Settings**: Allows adjustments to calculation parameters, Asr Mazhab, and Hijri date offset/language for increased accuracy specific to your location.

# Installation
- HACS: HACS -> Integrations -> three dots in the right upper corner -> Custom repositories. Copy and paste below link on Repository option box and select Integration in Category box. <pre><code>https://github.com/AndroX55/Mq-Islamic-Local-Prayer-Times</pre></code>
- Manually: download and extract Mq-Islamic-Local-Prayer-Times-main.zip and copy mq_praying_times directory along with everything in it to the custom_components directory of your Home Assistant. Typically, this directory can be found within your /config directory. For those using Hass.io, you can employ SAMBA for transferring the directory. In case you're utilizing Home Assistant Supervised, you might find the custom_components directory at /usr/share/hassio/homeassistant. If the custom_components directory doesn't exist, you'll have to create it first before moving the mq_praying_times directory and all included files into this location.

# Configuration
Settings -> Devices & services -> Add Integration -> Mq Islamic Local Prayer Times.

The configuration for the Mq-Islamic-Local-Prayer-Times integration can be completed during the initial installation, or it can be done at a later time. To reconfigure the integration, navigate to the Mq-Islamic-Local-Prayer-Times configuration page and click the 'Configure' button. Here, you will be able to adjust the following parameters:

- Time Zone: Your UTC offset in hours (supports decimals, e.g. `7` for WIB, `5.5` for IST, `-3.5`). Auto-filled from Home Assistant on initial setup.
- Latitude: Latitude of your location (auto-filled from Home Assistant).
- Longitude: Longitude of your location (auto-filled from Home Assistant).
- Elevation: Elevation above sea level in meters (auto-filled from Home Assistant).
- Fajr Angle: Angle for Fajr (usually between 15 - 20 degree).
- Dhuha Angle: Angle for Dhuha (usually between 3 - 5 degree).
- Isha Angle: Angle for Isha (night).
- Asr Calculation Method (Mazhab): Choose `Syafi'i / Jumhur (1x)` (default) or `Hanafi (2x)`.
- Ikhtiyat Subuh: Safety time for Fajr.
- Ikhtiyat Zuhur: Safety time for Zuhr (noon).
- Ikhtiyat Ashar: Safety time for Asr (afternoon).
- Ikhtiyat Maghrib: Safety time for Maghrib (sunset).
- Ikhtiyat Isya: Safety time for Isha.
- Ikhtiyat Syuruq: Safety time for Syuruq (sunrise).
- Ikhtiyat Dhuha: Safety time for Dhuha.
- Hijri Date Offset: Optional day adjustment (`-2` to `+2`, default `0`) for the Hijri date.
- Hijri Date Language: Choose `Follow Home Assistant` (default), `English`, or `Bahasa Indonesia`.

# Usage
The integration creates timestamp sensors (`SensorDeviceClass.TIMESTAMP`) grouped under a single device:
- `sensor.imsak`
- `sensor.subuh`
- `sensor.zuhur`
- `sensor.ashar`
- `sensor.maghrib`
- `sensor.isya`
- `sensor.dhuha`
- `sensor.syuruq`
- `sensor.last_third`

Each prayer time sensor exposes a timezone-aware timestamp as its main state and a `formatted_time` (`HH:MM`) attribute.

In addition, the integration provides a local (offline) Hijri Date sensor under the same device:
- `sensor.hijri_date`: Displays the formatted Umm al-Qura Hijri date (e.g. `18 Jumada al-Akhirah 1448 AH` or `18 Jumadil Akhir 1448 H`), automatically advancing at Maghrib, with extra attributes `day`, `month`, `month_name_en`, `month_name_id`, `year`, and `offset`.

You can trigger automations directly using Home Assistant's native `time` trigger:

```yaml
trigger:
  - platform: time
    at: sensor.zuhur
```

Or trigger 10 minutes before Zuhur using a native `offset`:

```yaml
trigger:
  - platform: time
    at:
      entity_id: sensor.zuhur
      offset: "-00:10:00"
```

Or read the `HH:MM` string directly from the `formatted_time` attribute:

```yaml
{{ state_attr('sensor.imsak', 'formatted_time') }}
```

# Support
For support, issues, or feature requests, please file an issue on the GitHub repository.
