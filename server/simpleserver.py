import grpc
import time
from concurrent import futures
import pingpong_pb2
import pingpong_pb2_grpc


# 实现服务
class PingPongServicer(pingpong_pb2_grpc.PingPongServiceServicer):
    def Ping(self, request, context):
        print(f"收到客户端消息: {request.message}")

        response = pingpong_pb2.PingResponse()
        response.message = "ping"

        print(f"向客户端发送: {response.message}")
        return response


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))

    pingpong_pb2_grpc.add_PingPongServiceServicer_to_server(PingPongServicer(), server)

    server.add_insecure_port('[::]:50051')

    server.start()
    print("服务器已启动，监听端口50051...")

    try:
        while True:
            time.sleep(86400)  # 一天的秒数
    except KeyboardInterrupt:
        server.stop(0)


if __name__ == '__main__':
    serve()
