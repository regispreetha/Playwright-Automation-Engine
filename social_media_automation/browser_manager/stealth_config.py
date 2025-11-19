"""
Stealth configuration for anti-detection measures
"""
from config.settings import settings


class StealthConfig:
    """Configuration for browser stealth and anti-detection"""

    @staticmethod
    def get_stealth_script() -> str:
        """Get JavaScript for stealth mode to avoid bot detection"""

        return """
        // Overwrite the `plugins` property to use a custom getter
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });

        // Overwrite the `plugins` property
        Object.defineProperty(navigator, 'plugins', {
            get: () => [1, 2, 3, 4, 5]
        });

        // Overwrite the `languages` property
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en']
        });

        // Overwrite the Chrome object
        window.chrome = {
            runtime: {}
        };

        // Pass the Permissions Test
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );

        // Pass the Plugins Length Test
        Object.defineProperty(navigator, 'plugins', {
            get: () => ({
                length: 3,
                0: {
                    name: 'Chrome PDF Plugin',
                    filename: 'internal-pdf-viewer',
                    description: 'Portable Document Format'
                },
                1: {
                    name: 'Chrome PDF Viewer',
                    filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai',
                    description: ''
                },
                2: {
                    name: 'Native Client',
                    filename: 'internal-nacl-plugin',
                    description: ''
                }
            })
        });

        // Pass the WebGL Test
        const getParameter = WebGLRenderingContext.prototype.getParameter;
        WebGLRenderingContext.prototype.getParameter = function(parameter) {
            if (parameter === 37445) {
                return 'Intel Inc.';
            }
            if (parameter === 37446) {
                return 'Intel Iris OpenGL Engine';
            }
            return getParameter(parameter);
        };

        // Canvas fingerprinting protection
        const originalToDataURL = HTMLCanvasElement.prototype.toDataURL;
        HTMLCanvasElement.prototype.toDataURL = function() {
            if (this.width > 0 && this.height > 0) {
                const context = this.getContext('2d');
                const imageData = context.getImageData(0, 0, this.width, this.height);
                for (let i = 0; i < imageData.data.length; i += 4) {
                    imageData.data[i] = imageData.data[i] ^ 1; // Slightly modify red channel
                }
                context.putImageData(imageData, 0, 0);
            }
            return originalToDataURL.apply(this, arguments);
        };

        // Audio fingerprinting protection
        const context = new AudioContext();
        const originalGetChannelData = AudioBuffer.prototype.getChannelData;
        AudioBuffer.prototype.getChannelData = function() {
            const data = originalGetChannelData.apply(this, arguments);
            for (let i = 0; i < data.length; i++) {
                data[i] = data[i] + Math.random() * 0.0001;
            }
            return data;
        };

        // Font fingerprinting protection
        const originalGetComputedStyle = window.getComputedStyle;
        window.getComputedStyle = function() {
            const style = originalGetComputedStyle.apply(this, arguments);
            if (style && style.fontFamily) {
                Object.defineProperty(style, 'fontFamily', {
                    get: () => 'Arial'
                });
            }
            return style;
        };

        // Screen resolution spoofing
        Object.defineProperty(screen, 'width', {
            get: () => 1920
        });
        Object.defineProperty(screen, 'height', {
            get: () => 1080
        });
        Object.defineProperty(screen, 'availWidth', {
            get: () => 1920
        });
        Object.defineProperty(screen, 'availHeight', {
            get: () => 1040
        });

        // Battery API spoofing
        if (navigator.getBattery) {
            const originalGetBattery = navigator.getBattery;
            navigator.getBattery = function() {
                return originalGetBattery().then(battery => {
                    Object.defineProperty(battery, 'charging', {
                        get: () => true
                    });
                    Object.defineProperty(battery, 'level', {
                        get: () => 1
                    });
                    Object.defineProperty(battery, 'chargingTime', {
                        get: () => 0
                    });
                    Object.defineProperty(battery, 'dischargingTime', {
                        get: () => Infinity
                    });
                    return battery;
                });
            };
        }

        // Media devices spoofing
        if (navigator.mediaDevices && navigator.mediaDevices.enumerateDevices) {
            const originalEnumerateDevices = navigator.mediaDevices.enumerateDevices;
            navigator.mediaDevices.enumerateDevices = function() {
                return originalEnumerateDevices().then(devices => {
                    return devices.map((device, index) => ({
                        deviceId: `device-${index}`,
                        groupId: `group-${index}`,
                        kind: device.kind,
                        label: device.label
                    }));
                });
            };
        }

        // Hardware concurrency spoofing
        Object.defineProperty(navigator, 'hardwareConcurrency', {
            get: () => 8
        });

        // Device memory spoofing
        Object.defineProperty(navigator, 'deviceMemory', {
            get: () => 8
        });

        // Connection spoofing
        if (navigator.connection) {
            Object.defineProperty(navigator.connection, 'rtt', {
                get: () => 50
            });
            Object.defineProperty(navigator.connection, 'downlink', {
                get: () => 10
            });
            Object.defineProperty(navigator.connection, 'effectiveType', {
                get: () => '4g'
            });
        }

        // Timezone spoofing
        Date.prototype.getTimezoneOffset = function() {
            return -new Date().getTimezoneOffset();
        };

        // Remove automation indicators
        delete navigator.__proto__.webdriver;

        // Console.log for debugging (can be removed in production)
        console.log('Stealth mode activated');
        """

    @staticmethod
    def get_mobile_user_agents() -> list:
        """Get list of mobile user agents for rotation"""
        return [
            # iPhone
            "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
            "Mozilla/5.0 (iPhone; CPU iPhone OS 15_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.6 Mobile/15E148 Safari/604.1",
            # Android
            "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Mobile Safari/537.36",
            "Mozilla/5.0 (Linux; Android 12; SM-G998B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Mobile Safari/537.36",
        ]

    @staticmethod
    def get_desktop_user_agents() -> list:
        """Get list of desktop user agents for rotation"""
        return [
            # Chrome on Windows
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            # Chrome on Mac
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            # Firefox on Windows
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
            # Firefox on Mac
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0",
            # Safari on Mac
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
            # Edge on Windows
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
        ]

    @staticmethod
    def get_viewport_sizes() -> list:
        """Get common viewport sizes for randomization"""
        return [
            {"width": 1920, "height": 1080},
            {"width": 1366, "height": 768},
            {"width": 1536, "height": 864},
            {"width": 1440, "height": 900},
            {"width": 1280, "height": 720},
            {"width": 2560, "height": 1440},
        ]

    @staticmethod
    def get_mobile_viewport_sizes() -> list:
        """Get common mobile viewport sizes"""
        return [
            {"width": 375, "height": 667},   # iPhone SE
            {"width": 390, "height": 844},   # iPhone 13
            {"width": 414, "height": 896},   # iPhone 11 Pro Max
            {"width": 360, "height": 640},   # Android
            {"width": 412, "height": 915},   # Pixel 7
        ]
