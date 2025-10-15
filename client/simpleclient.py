import grpc
import pingpong_pb2
import pingpong_pb2_grpc


def run(ip):
    # 连接服务器
    with grpc.insecure_channel(ip) as channel:
        # 创建存根
        stub = pingpong_pb2_grpc.PingPongServiceStub(channel)

        # 发送ping信号
        request = pingpong_pb2.PingRequest(message="ping")
        print(f"向服务端发送: {request.message}")

        # 接收响应
        response = stub.Ping(request)
        print(f"收到服务端响应: {response.message}")


if __name__ == '__main__':
    run('localhost:50051')
