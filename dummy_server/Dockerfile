FROM rust:slim-bookworm as builder

# Cache dependencies
COPY Cargo.toml Cargo.lock ./
RUN apt update 						\
	&& apt install -y openssl libssl-dev pkg-config
RUN mkdir src                       \
    && touch src/lib.rs
RUN cargo build --release

RUN rm -rf src
COPY src ./src
RUN cargo build --release

FROM debian:bookworm-slim
RUN apt update && apt install -y openssl
COPY --from=builder /target/release/dummy_server /usr/local/bin/dummy_server
EXPOSE 8080
ENTRYPOINT ["/usr/local/bin/dummy_server"]	