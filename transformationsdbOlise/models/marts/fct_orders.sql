with orders as (

    select * from {{ ref('stg_orders') }}

),

items as (

    select
        order_id,
        count(*)           as items_count,
        sum(price)         as items_total,
        sum(freight_value) as freight_total
    from {{ ref('stg_order_items') }}
    group by order_id

),

payments as (

    select
        order_id,
        sum(payment_value) as payment_total
    from {{ ref('stg_order_payments') }}
    group by order_id

),

reviews as (

    select
        order_id,
        avg(cast(review_score as decimal(4, 2))) as review_score
    from {{ ref('stg_order_reviews') }}
    group by order_id

),

final as (

    select
        o.order_id,
        o.customer_id,
        o.order_status,
        o.purchased_at,
        o.delivered_at,
        o.estimated_delivery_at,
        i.items_count,
        i.items_total,
        i.freight_total,
        p.payment_total,
        r.review_score,
        datediff(day, o.purchased_at, o.delivered_at) as delivery_days,
        case
            when o.delivered_at > o.estimated_delivery_at then 1
            else 0
        end as is_late
    from orders o
    left join items    i on o.order_id = i.order_id
    left join payments p on o.order_id = p.order_id
    left join reviews  r on o.order_id = r.order_id

)

select * from final