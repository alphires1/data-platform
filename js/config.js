/**
 * 前端配置文件
 * 集中管理服务器地址等配置
 */
window.AppConfig = {
    server: {
        host: '192.168.200.1',
        port: 15097
    },
    
    get baseUrl() {
        return `http://${this.server.host}:${this.server.port}`;
    },
    
    getApiUrl: function(endpoint) {
        return `${this.baseUrl}${endpoint}`;
    }
};
