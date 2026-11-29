with items as (

    select * from {{ ref('stg_order_items') }}

),

orders as (

    select
        order_id,
        customer_id,
        order_status,
        purchased_at
    from {{ ref('stg_orders') }}

),

final as (

    select
        cast(i.order_id as varchar(50)) + '-' + cast(i.order_item_id as varchar(10)) as order_item_key,
        i.order_id,
        i.order_item_id,
        i.product_id,
        i.seller_id,
        o.customer_id,
        o.order_status,
        o.purchased_at,
        i.price,
        i.freight_value,
        i.price + i.freight_value as item_total
    from items i
    left join orders o
        on i.order_id = o.order_id

)

select * from final